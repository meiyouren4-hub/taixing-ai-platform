FROM postgres:15-alpine
COPY postgres/init/*.sql /docker-entrypoint-initdb.d/
COPY postgres/schemas/*.sql /docker-entrypoint-initdb.d/
EXPOSE 5432
