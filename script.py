from pathlib import Path
import uuid
from datetime import datetime

import geopandas as gpd
import pandas as pd

INPUT_DIR = Path("./files")
OUTPUT_DIR = Path("./output")
SQL_FILENAME = "infrastructure_geometries_insert.sql"

SHP_PATTERN = "*Stream.shp"
REQUIRED_COLUMN = "W05_004"
COLUMNS_TO_KEEP = ["W05_002", "W05_004", "geometry"]

SOURCE_CRS = 4612  # JGD2000
OUTPUT_CRS = 4326  # WGS84

USER_ID = "22222222-2222-2222-2222-222222222222"
CATEGORY = 1


def load_shapefiles(input_dir: Path) -> list[gpd.GeoDataFrame]:
    gdfs: list[gpd.GeoDataFrame] = []
    for shp_file in input_dir.glob(SHP_PATTERN):
        try:
            print(f"Reading {shp_file.name}...")
            gdf = gpd.read_file(shp_file)

            if gdf.crs is None:
                print(f"  No CRS found. Assuming EPSG:{SOURCE_CRS} (JGD2000)")
                gdf = gdf.set_crs(epsg=SOURCE_CRS)
            print(f"  CRS: {gdf.crs}")

            if REQUIRED_COLUMN not in gdf.columns:
                print(f"  Skipped: '{REQUIRED_COLUMN}' column not found.")
                continue

            gdf = gdf[COLUMNS_TO_KEEP]
            gdfs.append(gdf)
        except Exception as e:
            print(f"  Error reading {shp_file.name}: {e}")
    return gdfs


def build_insert_sql(row: pd.Series, user_id: str, now: str) -> str:
    id_ = str(uuid.uuid4())
    code = row["W05_002"]
    name = row["W05_004"].replace("'", "''")
    wkt = row["geometry"].wkt
    return f"""INSERT INTO infrastructure_geometries (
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
  {CATEGORY},
  '{name}',
  ST_SetSRID(ST_GeomFromText('{wkt}'), {OUTPUT_CRS}),
  '{now}',
  '{user_id}',
  '{now}',
  '{user_id}',
  NULL,
  NULL
);"""


def generate_sql_file(gdf: gpd.GeoDataFrame, output_path: Path) -> None:
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    sql_lines = [build_insert_sql(row, USER_ID, now) for _, row in gdf.iterrows()]
    output_path.write_text("\n".join(sql_lines), encoding="utf-8")
    print(f"SQL insert文を {output_path} に出力しました。({len(sql_lines)}件)")


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    gdfs = load_shapefiles(INPUT_DIR)
    if not gdfs:
        print("No valid Stream shapefiles found.")
        return

    combined = gpd.GeoDataFrame(pd.concat(gdfs, ignore_index=True), crs=SOURCE_CRS)
    combined = combined.to_crs(epsg=OUTPUT_CRS)

    generate_sql_file(combined, OUTPUT_DIR / SQL_FILENAME)


if __name__ == "__main__":
    main()
