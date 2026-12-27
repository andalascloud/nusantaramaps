FROM postgis/postgis:16-3.7
RUN apt-get update && apt-get install -y --no-install-recommends osm2pgsql ca-certificates && rm -rf /var/lib/apt/lists/*
COPY indonesia.lua /profiles/indonesia.lua
COPY import.sh /usr/local/bin/import-osm
RUN chmod 0755 /usr/local/bin/import-osm
ENTRYPOINT ["/usr/local/bin/import-osm"]
