import os
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
load_dotenv()
e = create_engine(os.getenv("DATABASE_URL"))
c = e.connect()
for t in ["admin_units", "roads", "schools", "hospitals"]:
    n = c.execute(text(f"SELECT COUNT(*) FROM {t}")).scalar()
    print(f"{t}: {n} rows")
