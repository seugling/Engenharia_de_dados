"""Integração dbt: base temporária construída com o SQL e os CSVs do PA1."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

import duckdb


ROOT = Path(__file__).resolve().parents[1]
DIMENSIONS = ('dim_date', 'dim_customer', 'dim_product', 'dim_seller', 'dim_order_status')


class IncrementalTest(unittest.TestCase):
    def test_multiple_days_rerun_corrections_empty_batch_and_dimensions(self):
        with tempfile.TemporaryDirectory() as directory:
            temp = Path(directory)
            database = temp / 'pa2.duckdb'
            raw = temp / 'raw'
            # O SQL do PA1 usa caminhos relativos à raiz do projeto.
            old_cwd = Path.cwd()
            try:
                os.chdir(ROOT)
                with duckdb.connect(str(database)) as con:
                    con.execute((ROOT / 'sql/build_model.sql').read_text())
                    con.execute('delete from mart.fact_order_item')
                    fact_schema = con.execute('describe mart.fact_order_item').fetchall()
                    con.execute('create schema baseline')
                    for table in DIMENSIONS:
                        con.execute(f'create table baseline.{table} as select * from mart.{table}')
                    customer, customer_sk = con.execute('select customer_id, customer_sk from mart.dim_customer limit 1').fetchone()
                    product, product_sk = con.execute('select product_id, product_sk from mart.dim_product limit 1').fetchone()
                    seller, seller_sk = con.execute('select seller_id, seller_sk from mart.dim_seller where seller_sk <> -1 limit 1').fetchone()
                    status_sk = con.execute("select order_status_sk from mart.dim_order_status where order_status='delivered'").fetchone()[0]
            finally:
                os.chdir(old_cwd)

            def write_batch(day, item_numbers, price=10):
                folder = raw / f'date={day}'
                folder.mkdir(parents=True, exist_ok=True)
                items = [dict(order_id=f'order-{day}', order_item_id=number,
                              customer_id=customer, product_id=product,
                              seller_id=seller, order_status='delivered',
                              order_purchase_timestamp=f'{day} 12:00:00',
                              price=price, freight_value=2.5)
                         for number in item_numbers]
                (folder / 'page-001.json').write_text(json.dumps(
                    dict(date=day, page=1, total_pages=1, items=items)), encoding='utf-8')

            def run(day, select='+fact_order_item', extra=(), succeeds=True):
                command = [shutil.which('dbt') or str(ROOT / '.venv/bin/dbt'),
                           '--log-path', str(temp / 'logs'), 'run',
                           '--profiles-dir', '.', '--target-path', str(temp / 'target'),
                           '--select', select, '--vars', json.dumps({'execution_date': day}),
                           *extra]
                result = subprocess.run(command, cwd=ROOT / 'dbt',
                                        env=dict(os.environ, PA2_DB_PATH=str(database), PA2_RAW_DIR=str(raw)),
                                        capture_output=True, text=True)
                detail = result.stdout + result.stderr
                if result.returncode != 0 and succeeds:
                    detail += (temp / 'logs/dbt.log').read_text()[-18000:]
                self.assertEqual(result.returncode == 0, succeeds, detail)

            def check(expected_count):
                with duckdb.connect(str(database), read_only=True) as con:
                    self.assertEqual(con.execute('select count(*) from mart.fact_order_item').fetchone()[0], expected_count)
                    self.assertEqual(con.execute('describe mart.fact_order_item').fetchall(), fact_schema)
                    self.assertEqual(con.execute('''select count(*) from (
                        select order_id, order_item_id from mart.fact_order_item
                        group by all having count(*) > 1)''').fetchone()[0], 0)
                    for table in DIMENSIONS:
                        delta = con.execute(f'''select count(*) from (
                            (select * from mart.{table} except all select * from baseline.{table})
                            union all
                            (select * from baseline.{table} except all select * from mart.{table}))''').fetchone()[0]
                        self.assertEqual(delta, 0, table)
                    self.assertEqual(con.execute("select count(*) from duckdb_tables() where schema_name = 'staging_mart'").fetchone()[0], 0)

            write_batch('2018-05-04', [1, 2])
            write_batch('2018-05-03', [1])
            run('2018-05-04')
            check(2)
            run('2018-05-03')  # Backfill fora de ordem deve inserir normalmente.
            check(3)
            # Staging de outra data deve falhar sem modificar a fato.
            run('2018-05-04', select='fact_order_item', succeeds=False)
            check(3)
            write_batch('2018-05-04', [1, 2], price=20)
            run('2018-05-04', extra=('--full-refresh',))
            check(3)  # Nem full-refresh pode apagar o histórico deste modelo.
            with duckdb.connect(str(database), read_only=True) as con:
                rows = con.execute('''select date_sk, customer_sk, product_sk,
                    seller_sk, order_status_sk, item_price, gross_value
                    from mart.fact_order_item order by purchase_ts, order_item_id''').fetchall()
                self.assertEqual(rows, [
                    (20180503, customer_sk, product_sk, seller_sk, status_sk, 10, 12.5),
                    (20180504, customer_sk, product_sk, seller_sk, status_sk, 20, 22.5),
                    (20180504, customer_sk, product_sk, seller_sk, status_sk, 20, 22.5),
                ])
            write_batch('2018-05-05', [])
            run('2018-05-05')
            check(3)


if __name__ == '__main__':
    unittest.main()
