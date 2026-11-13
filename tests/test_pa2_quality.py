"""Verifica a barreira dbt e a evidência com lotes sintéticos isolados."""
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import tempfile
import unittest

import duckdb

from src.run_quality import run_quality


class QualityGateTest(unittest.TestCase):
    def test_clean_load_bad_batch_and_missing_input(self):
        with tempfile.TemporaryDirectory() as directory:
            temp = Path(directory)
            database = temp / 'quality.duckdb'
            raw = temp / 'raw'
            evidence = temp / 'evidence'
            with duckdb.connect(str(database)) as con:
                con.execute('''
                    create schema mart;
                    create table mart.dim_date as select 20180503::integer as date_sk;
                    create table mart.dim_customer as
                        select 'c1' as customer_id, 1::bigint as customer_sk
                        union all select 'c2', 2;
                    create table mart.dim_product as select 'p1' as product_id, 1::bigint as product_sk;
                    create table mart.dim_seller as select 's1' as seller_id, 1::bigint as seller_sk;
                    create table mart.dim_order_status as select 'delivered' as order_status, 1::bigint as order_status_sk;
                    create table mart.fact_order_item (
                        date_sk integer, customer_sk bigint, product_sk bigint,
                        seller_sk bigint, order_status_sk bigint, order_id varchar,
                        order_item_id bigint, item_price double, freight_value double,
                        gross_value double, shipping_limit_ts timestamp, purchase_ts timestamp);
                ''')
            base = dict(order_id='order1', order_item_id=1, customer_id='c1',
                        product_id='p1', seller_id='s1', order_status='delivered',
                        order_purchase_timestamp='2018-05-03 12:00:00', price=10, freight_value=2)

            def write(items):
                folder = raw / 'date=2018-05-03'
                folder.mkdir(parents=True, exist_ok=True)
                (folder / 'page-001.json').write_text(json.dumps(dict(
                    date='2018-05-03', page=1, total_pages=1, items=items)), encoding='utf-8')

            def execute(day='2018-05-03'):
                with redirect_stdout(io.StringIO()):
                    code, output = run_quality(day, database, raw, evidence, load_mart=True)
                self.assertEqual(output, evidence / 'results.md')
                self.assertEqual(list(evidence.iterdir()), [output])
                return code, output.read_text(), output

            write([base, dict(base, order_item_id=2)])
            code, clean, output = execute()
            self.assertEqual(code, 0, clean)
            self.assertIn('carregado', clean)
            self.assertIn('26/26', clean)
            self.assertIn('0 → 2', clean)
            with duckdb.connect(str(database), read_only=True) as con:
                before = con.execute('select * from mart.fact_order_item order by order_item_id').fetchall()
            write([
                base, base,  # Duplicação da chave composta.
                dict(base, order_item_id=2, customer_id='c2'),  # Cabeçalho inconsistente.
                dict(base, order_id=None, order_item_id=None, price=None, seller_id=None),
                dict(base, order_id='orphan', customer_id='missing', product_id='missing',
                     seller_id='missing', order_status='invalid', price=-10, freight_value='Infinity'),
                dict(base, order_id='wrong-day', order_purchase_timestamp='2018-05-04 10:00:00', freight_value=-1),
                dict(base, order_id='bad-type', order_item_id='1.5', price='NaN', order_purchase_timestamp='invalid'),
            ])
            code, bad, output = execute()
            self.assertNotEqual(code, 0)
            self.assertIn('REPROVADO', bad)
            self.assertIn('bloqueado', bad)
            self.assertEqual(bad.count('| 2018-05-03 |'), 1)
            failures = bad
            for required in ('unique_order_item', 'purchase_matches_batch_date', 'order_header_consistency'):
                self.assertIn(required, failures)
            for family in ('not_null_', 'relationships_', 'finite_minimum_'):
                self.assertIn(family, failures)
            with duckdb.connect(str(database), read_only=True) as con:
                self.assertEqual(con.execute('select * from mart.fact_order_item order by order_item_id').fetchall(), before)
            code, missing, output = execute('2018-05-06')
            self.assertNotEqual(code, 0)
            self.assertIn('ERRO', missing)
            self.assertIn('bloqueado', missing)
            self.assertIn('0/0', missing)
            self.assertIn('Falha no staging', missing)
            self.assertEqual(sum(line.startswith('| 20') for line in missing.splitlines()), 2)


if __name__ == '__main__':
    unittest.main()
