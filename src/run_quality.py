"""PA2 Task 3: staging -> dbt test -> mart opcional, com um relatório centralizado."""
import argparse
from collections import Counter
from datetime import date, datetime, timezone
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

import duckdb

ROOT = Path(__file__).resolve().parents[1]


def execution_date(value):
    if date.fromisoformat(value).isoformat() != value:
        raise argparse.ArgumentTypeError('Use YYYY-MM-DD.')
    return value


def fact_count(database):
    with duckdb.connect(str(database), read_only=True) as con:
        return con.execute('select count(*) from mart.fact_order_item').fetchone()[0]


def run_quality(day, database, raw_dir, evidence_dir, load_mart=False):
    """Retorna (exit_code, arquivo_de_relatorio). Executar uma data por vez."""
    run_id = datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')
    summary = dict(execution_date=day, run_id=run_id, database=str(database),
                   load_mart=load_mart, status='error', stages=[], tests=[],
                   fact_before=None, fact_after=None, mart_status='not_requested' if not load_mart else 'blocked')
    exit_code = 1
    try:
        if not database.is_file():
            raise FileNotFoundError(f'Inicialize a base PA2 primeiro: {database}')
        summary['fact_before'] = fact_count(database)
        dbt = Path(sys.executable).with_name('dbt')
        if not dbt.is_file():
            raise FileNotFoundError('dbt não encontrado no ambiente Python atual.')
        env = dict(os.environ, PA2_DB_PATH=str(database), PA2_RAW_DIR=str(raw_dir),
                   DBT_SEND_ANONYMOUS_USAGE_STATS='false')
        with tempfile.TemporaryDirectory() as directory:
            temp = Path(directory)

            def execute(label, command, selection):
                # Targets separados: uma falha não reutiliza resultados anteriores.
                target = temp / label
                args = [str(dbt), '--log-path', str(temp / 'logs'), command,
                        '--profiles-dir', '.', '--target-path', str(target),
                        '--select', selection, '--vars', json.dumps({'execution_date': day})]
                result = subprocess.run(args, cwd=ROOT / 'dbt', env=env,
                                        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
                print(result.stdout, end='', flush=True)
                summary['stages'].append(dict(stage=label, returncode=result.returncode))
                return result.returncode

            if execute('staging', 'run', 'stg_order_items') != 0:
                raise RuntimeError('Falha no staging; testes e mart não executados.')
            test_exit = execute('tests', 'test', 'stg_order_items')
            results_path = temp / 'tests/run_results.json'
            if not results_path.is_file():
                raise RuntimeError('dbt não produziu os resultados dos testes.')
            results = json.loads(results_path.read_text())['results']
            manifest = json.loads((temp / 'tests/manifest.json').read_text())
            for result in results:
                node = manifest['nodes'][result['unique_id']]
                summary['tests'].append(dict(
                    name=node['name'], status=result['status'], failures=result.get('failures'),
                    seconds=result['execution_time'], message=result.get('message', ''),
                    original_file_path=node['original_file_path']))
            # Falhar também se a seleção não encontrar testes ou houver erros/warnings.
            passed = test_exit == 0 and bool(results) and all(r['status'] == 'pass' for r in results)
            if not passed:
                summary['status'] = 'failed'
            else:
                summary['status'] = 'passed'
                exit_code = 0
                if load_mart:
                    code = execute('mart', 'run', 'fact_order_item')
                    summary['mart_status'] = 'loaded' if code == 0 else 'error'
                    if code != 0:
                        summary['status'] = 'error'
                        exit_code = 1
    except Exception as error:
        summary['status'] = 'error'
        summary['error'] = str(error)
        exit_code = 1
    finally:
        if summary['fact_before'] is not None:
            try:
                summary['fact_after'] = fact_count(database)
            except Exception as error:
                summary['error'] = str(error)
                summary['status'] = 'error'
                exit_code = 1
        report = save_report(summary, evidence_dir)
        print(f'\nResultado: {report}', flush=True)
    return exit_code, report


def save_report(summary, evidence_dir):
    """Mantém somente o resultado mais recente de cada data em um único Markdown."""
    evidence_dir.mkdir(parents=True, exist_ok=True)
    report = evidence_dir / 'results.md'
    rows = {}
    if report.exists():
        for line in report.read_text(encoding='utf-8').splitlines():
            if line.startswith('| 20'):
                rows[line.split('|')[1].strip()] = line
    counts = Counter(test['status'] for test in summary['tests'])
    failures = [
        f"{t['name'].replace('stg_order_items_', '')}: {t.get('failures', '?')} ({t['status']})"
        for t in summary['tests'] if t['status'] != 'pass'
    ]
    if summary.get('error'):
        failures.append(summary['error'])
    details = '; '.join(failures) or '—'
    details = ' '.join(details.split()).replace('|', '/')
    status = {'passed': 'APROVADO', 'failed': 'REPROVADO', 'error': 'ERRO'}[summary['status']]
    mart = {'not_requested': 'não solicitado', 'blocked': 'bloqueado',
            'loaded': 'carregado', 'error': 'erro'}[summary['mart_status']]
    day = summary['execution_date']
    rows[day] = (f"| {day} | {summary['run_id']} | {status} | "
                 f"{counts['pass']}/{len(summary['tests'])} | {mart} | "
                 f"{summary['fact_before']} → {summary['fact_after']} | {details} |")
    header = ('# PA2 — Task 3: resultados dos testes\n\n'
              'Última execução por data. Testes: unicidade, nulos, referências, limites numéricos e regras de negócio.\n'
              'As contagens de falhas podem incluir a mesma linha em vários testes.\n\n'
              '| Data do lote | Executado em | Resultado | Testes aprovados/total | Carga da fato | Linhas antes → depois | Falhas / erro |\n'
              '| --- | --- | --- | ---: | --- | ---: | --- |\n')
    report.write_text(header + '\n'.join(rows[day] for day in sorted(rows)) + '\n', encoding='utf-8')
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--date', required=True, type=execution_date)
    parser.add_argument('--load-mart', action='store_true', help='Carregar a fato somente se todos os testes passarem.')
    parser.add_argument('--database', type=Path, default=Path(os.environ.get('PA2_DB_PATH', ROOT / 'northmart_pa2.duckdb')))
    parser.add_argument('--raw-dir', type=Path, default=Path(os.environ.get('PA2_RAW_DIR', ROOT / 'data/raw/orders')))
    parser.add_argument('--evidence-dir', type=Path, default=ROOT / 'evidence/pa2_task3')
    args = parser.parse_args()
    code, _ = run_quality(args.date, args.database.resolve(), args.raw_dir.resolve(),
                          args.evidence_dir.resolve(), args.load_mart)
    return code


if __name__ == '__main__':
    sys.exit(main())
