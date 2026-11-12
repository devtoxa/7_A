

```
winget install -e --id PostgreSQL.PostgreSQL.17
C:\Program Files\PostgreSQL\17\bin 
psql --version
```

```
PS C:\> chcp 65001                        # 한글 깨짐 방지
PS C:\> psql -U postgres -h localhost      # 설치 때 정한 비밀번호 postgres
postgres=# CREATE USER logi WITH PASSWORD 'logi';
postgres=# CREATE DATABASE smartlogi OWNER logi ENCODING 'UTF8' TEMPLATE template0;
postgres=# \q
PS C:\> psql -U logi -h localhost -d smartlogi
smartlogi=> SELECT current_user, version();

```


```
pip install "psycopg[binary]"
$env:DB_URL="postgresql+psycopg://logi:logi@localhost:5432/smartlogi"     # Windows
```

```

python -m scripts.init_db
```

```
https://www.heidisql.com/
```

