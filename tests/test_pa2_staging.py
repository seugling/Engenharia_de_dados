"""Verifica o staging dbt com respostas sintéticas, numa base temporária.

Não substitui os testes de qualidade dbt exigidos na Task 3.
"""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

import duckdb


ROOT = Path(__file__).resolve().parents[1]


class StagingTest(unittest.TestCase):
    def test_types_normalization_invalid_rows_and_rerun(self):
        with tempfile.TemporaryDirectory() as directory:
            temp = Path(directory)
            raw = temp / 'raw'
            batch = raw / 'date=2018-05-03'
            batch.mkdir(parents=True)
            valid = {
                'order_id': ' order-1 ', 'order_item_id': '1',
                'customer_id': ' customer-1 ', 'product_id': 'product-1',
                'seller_id': 'seller-1', 'order_status': ' Delivered ',
                'order_purchase_timestamp': ' 2018-05-03 10:21:07 ',
                'price': '59.9', 'freight_value': '13.2',
            }
            invalid = dict(valid, order_id=' ', order_item_id='1.5',
                           price='invalid', order_purchase_timestamp='invalid')
            negative = dict(valid, order_id='negative', price='-5')
            for page, items in enumerate([[valid, valid], [invalid, negative]], 1):
                (batch / f'page-{page:03d}.json').write_text(json.dumps({
                    'date': '2018-05-03', 'page': page,
                    'total_pages': 2, 'items': items,
                }), encoding='utf-8')
            # Uma data vizinha não deve entrar no lote atual.
            other = raw / 'date=2018-05-04'
            other.mkdir()
            (other / 'page-001.json').write_text(json.dumps({
                'date': '2018-05-04', 'page': 1, 'total_pages': 1,
                'items': [valid],
            }), encoding='utf-8')
            database = temp / 'test.duckdb'
            env = dict(os.environ, PA2_DB_PATH=str(database), PA2_RAW_DIR=str(raw))
            dbt = shutil.which('dbt') or str(ROOT / '.venv' / 'bin' / 'dbt')
            command = [
                dbt, '--log-path', str(temp / 'logs'), 'run',
                '--profiles-dir', '.', '--target-path', str(temp / 'target'),
                '--select', 'stg_order_items',
                '--vars', json.dumps({'execution_date': '2018-05-03'}),
            ]
            for _ in range(2):
                result = subprocess.run(command, cwd=ROOT / 'dbt', env=env,
                                        capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                with duckdb.connect(str(database), read_only=True) as con:
                    self.assertEqual(con.execute('select count(*) from staging.stg_order_items').fetchone()[0], 4)
                    types = {row[0]: row[1] for row in con.execute('describe staging.stg_order_items').fetchall()}
                    for name, expected in {
                        'order_id': 'VARCHAR', 'order_item_id': 'BIGINT',
                        'item_price': 'DOUBLE', 'freight_value': 'DOUBLE',
                        'gross_value': 'DOUBLE', 'purchase_ts': 'TIMESTAMP',
                        'shipping_limit_ts': 'TIMESTAMP', 'purchase_date': 'DATE',
                        'date_sk': 'INTEGER', 'execution_date': 'DATE',
                    }.items():
                        self.assertEqual(types[name], expected)
                    rows = con.execute("""
                        select customer_id, order_status, date_sk, gross_value,
                               shipping_limit_ts
                        from staging.stg_order_items where order_id = 'order-1'
                    """).fetchall()
                    self.assertEqual(len(rows), 2)  # Duplicados não são ocultados.
                    self.assertEqual(rows[0][:3], ('customer-1', 'delivered', 20180503))
                    self.assertAlmostEqual(rows[0][3], 73.1)
                    self.assertIsNone(rows[0][4])
                    self.assertEqual(con.execute("""
                        select order_item_id, purchase_ts, item_price, gross_value
                        from staging.stg_order_items where order_id is null
                    """).fetchone(), (None, None, None, None))
                    self.assertEqual(con.execute("""
                        select item_price from staging.stg_order_items
                        where order_id = 'negative'
                    """).fetchone()[0], -5)

            # Lote válido sem itens: mantém o esquema e remove o lote anterior.
            for page in batch.glob('page-*.json'):
                page.write_text(json.dumps({'items': []}), encoding='utf-8')
            result = subprocess.run(command, cwd=ROOT / 'dbt', env=env,
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            with duckdb.connect(str(database), read_only=True) as con:
                self.assertEqual(con.execute('select count(*) from staging.stg_order_items').fetchone()[0], 0)
                empty_types = {row[0]: row[1] for row in con.execute('describe staging.stg_order_items').fetchall()}
                self.assertEqual(empty_types, types)


if __name__ == '__main__':
    unittest.main()
