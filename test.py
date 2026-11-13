import duckdb

with duckdb.connect("northmart_pa2.duckdb", read_only=True) as con:
    resultado = con.sql("SELECT * FROM mart.fact_order_item").df()

print(resultado)