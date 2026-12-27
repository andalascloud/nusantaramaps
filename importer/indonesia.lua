local points = osm2pgsql.define_table({name='osm_points', ids={type='node', id_column='osm_id'}, columns={{column='tags', type='jsonb'}, {column='geom', type='point', projection=4326}}})
local lines = osm2pgsql.define_table({name='osm_lines', ids={type='way', id_column='osm_id'}, columns={{column='tags', type='jsonb'}, {column='geom', type='linestring', projection=4326}}})
local polygons = osm2pgsql.define_table({name='osm_polygons', ids={type='way', id_column='osm_id'}, columns={{column='tags', type='jsonb'}, {column='geom', type='geometry', projection=4326}}})
local areas = osm2pgsql.define_table({name='osm_areas', ids={type='relation', id_column='osm_id'}, columns={{column='tags', type='jsonb'}, {column='geom', type='multipolygon', projection=4326}}})
function osm2pgsql.process_node(object)
  if next(object.tags) then points:insert({osm_id=object.id, tags=object.tags, geom=object:as_point()}) end
end
function osm2pgsql.process_way(object)
  if not next(object.tags) then return end
  if object.is_closed then
    local geom=object:as_polygon()
    if geom then polygons:insert({osm_id=object.id, tags=object.tags, geom=geom}) end
  else
    local geom=object:as_linestring()
    if geom then lines:insert({osm_id=object.id, tags=object.tags, geom=geom}) end
  end
end
function osm2pgsql.process_relation(object)
  if object.tags.type=='multipolygon' or object.tags.type=='boundary' then
    local geom=object:as_multipolygon()
    if geom then areas:insert({osm_id=object.id, tags=object.tags, geom=geom}) end
  end
end
