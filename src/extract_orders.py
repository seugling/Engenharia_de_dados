
import argparse
import os
import time
from datetime import date
from pathlib import Path

import requests


# Diretório raiz do projeto
ROOT = Path(__file__).resolve().parents[1]

# Configurações da API
API_URL = os.environ.get("NORTHMART_API_URL", "http://localhost:8000/orders")
MAX_RETRIES = 4
RETRY_DELAY = 1


def request_page(session, execution_date, page):
    """
    Consulta uma página da API.
    Repete a requisição em caso de falha temporária.
    """

    params = {
        "date": execution_date,
        "page": page
    }

    for attempt in range(MAX_RETRIES):
        try:
            response = session.get(
                API_URL,
                params=params,
                timeout=30
            )

            # HTTP 503: serviço temporariamente indisponível
            if response.status_code == 503:
                raise requests.exceptions.HTTPError(
                    "HTTP 503: serviço temporariamente indisponível",
                    response=response
                )

            response.raise_for_status()

            return response

        except (
            requests.exceptions.ConnectionError,
            requests.exceptions.Timeout,
        ) as error:
            print(f"Falha de conexão na página {page}: {error}")

        except requests.exceptions.HTTPError as error:
            # Outros erros HTTP não devem ser repetidos.
            if error.response is None or error.response.status_code != 503:
                raise

            print(f"HTTP 503 na página {page}.")

        # Se ainda existem tentativas, aguarda antes de repetir.
        if attempt < MAX_RETRIES - 1:
            delay = RETRY_DELAY * (2 ** attempt)
            print(f"Nova tentativa em {delay} segundo(s)...")
            time.sleep(delay)

    raise RuntimeError(
        f"Não foi possível consultar a página {page} "
        f"após {MAX_RETRIES} tentativas."
    )


def extract_orders(execution_date):
    """
    Extrai todas as páginas de uma data e salva
    as respostas originais na camada raw.
    """

    # Valida o formato da data.
    date.fromisoformat(execution_date)

    # Cria o diretório específico da data e remove páginas antigas,
    # para que uma reexecução não deixe JSON de um lote anterior.
    output_dir = (
        ROOT
        / "data"
        / "raw"
        / "orders"
        / f"date={execution_date}"
    )

    output_dir.mkdir(parents=True, exist_ok=True)
    for stale in output_dir.glob("page-*.json"):
        stale.unlink()

    total_items = 0

    with requests.Session() as session:

        # Primeira página: precisamos descobrir total_pages.
        response = request_page(
            session,
            execution_date,
            page=1
        )

        payload = response.json()
        total_pages = payload["total_pages"]

        # Salva a resposta original, sem transformar os dados.
        output_file = output_dir / "page-001.json"
        output_file.write_bytes(response.content)

        total_items += len(payload["items"])

        print(f"Página 1/{total_pages} extraída.")

        # Busca as páginas restantes.
        for page in range(2, total_pages + 1):

            response = request_page(
                session,
                execution_date,
                page
            )

            payload = response.json()

            output_file = output_dir / f"page-{page:03d}.json"
            output_file.write_bytes(response.content)

            total_items += len(payload["items"])

            print(f"Página {page}/{total_pages} extraída.")

    print("\nExtração concluída!")
    print(f"Data: {execution_date}")
    print(f"Páginas: {total_pages}")
    print(f"Itens extraídos: {total_items}")
    print(f"Arquivos salvos em: {output_dir}")


if __name__ == "__main__":

    parser = argparse.ArgumentParser(
        description="Extrai pedidos da API NorthMart."
    )

    parser.add_argument(
        "--date",
        required=True,
        help="Data da extração no formato YYYY-MM-DD."
    )

    args = parser.parse_args()

    extract_orders(args.date)
