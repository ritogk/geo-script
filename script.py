from pathlib import Path
import geopandas as gpd
import pandas as pd
import uuid
from datetime import datetime

input_dir = Path('./files')
output_dir = Path('./output')
output_dir.mkdir(parents=True, exist_ok=True)

gdfs = []

for shp_file in input_dir.glob('*Stream.shp'):
    try:
        print(f"Reading {shp_file.name}...")
        gdf = gpd.read_file(shp_file)

        # CRS未定義なら JGD2000 を仮定
        if gdf.crs is None:
            print(f"  No CRS found. Assuming EPSG:4612 (JGD2000)")
            gdf = gdf.set_crs(epsg=4612)
        print(gdf.crs)
        # 必要カラムチェック
        if 'W05_004' not in gdf.columns:
            print(f"  Skipped: 'W05_004' column not found.")
            continue

        # カラム整理
        gdf = gdf[['W05_002', 'W05_004', 'geometry']]
        gdfs.append(gdf)

    except Exception as e:
        print(f"  Error reading {shp_file.name}: {e}")

# 結合処理
if gdfs:
    combined_gdf = gpd.GeoDataFrame(pd.concat(gdfs, ignore_index=True), crs=4612)

    # GeoJSON保存用にEPSG:4326（WGS84）へ変換
    combined_gdf = combined_gdf.to_crs(epsg=4326)

    # SQL生成処理（全レコード出力、user_id指定可）
    user_id = '22222222-2222-2222-2222-222222222222'  # 必要に応じて変更
    now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    sql_lines = []
    for _, row in combined_gdf.iterrows():
        id_ = str(uuid.uuid4())
        category = 1
        code = row['W05_002']
        name = row['W05_004'].replace("'", "''")
        wkt = row['geometry'].wkt
        sql = f"""INSERT INTO infrastructure_geometries (
  id,
  group_code,
  category,
  name,
  geometry,
  created_at,
  created_user_id,
  updated_at,
  updated_user_id,
  deleted_at,
  deleted_user_id
) VALUES (
  '{id_}',
  {code},
  {category},
  '{name}',
  ST_SetSRID(ST_GeomFromText('{wkt}'), 4326),
  '{now}',
  '{user_id}',
  '{now}',
  '{user_id}',
  NULL,
  NULL
);"""
        sql_lines.append(sql)
    sql_output_path = output_dir / "infrastructure_geometries_insert.sql"
    with open(sql_output_path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(sql_lines))
    print(f"✅ 全レコード分のSQL insert文を {sql_output_path} に出力しました。")
else:
    print("⚠️ No valid Stream shapefiles found.")
