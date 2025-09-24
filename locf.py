import mysql.connector

conn = mysql.connector.connect(
    host="localhost",
    user="root",
    password="yashu1112",
    database="student"
)
cursor = conn.cursor()

polygon_wkt = "POLYGON((77.1 28.6, 77.2 28.6, 77.2 28.7, 77.1 28.7, 77.1 28.6))"
query = "INSERT INTO map_regions (name, region) VALUES (%s, ST_GeomFromText(%s))"
cursor.execute(query, ("Campus Area", polygon_wkt))
conn.commit()

cursor.close()
conn.close()
