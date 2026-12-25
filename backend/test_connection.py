
from sqlalchemy import text
from database import engine

try:
    with engine.connect() as connection:
        result = connection.execute(
            text("SELECT DATABASE(), VERSION()")
        )
        database, version = result.fetchone()

        print("MySQL Connected Successfully!")
        print("Database:", database)
        print("MySQL Version:", version)

except Exception as error:
    print("Connection Failed!")
    print(error)
