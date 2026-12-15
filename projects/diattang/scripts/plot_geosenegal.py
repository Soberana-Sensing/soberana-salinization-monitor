"""Preview GeoSenegal layers for ND-28-II (Ziguinchor) on one map."""

import zipfile
from pathlib import Path

import geopandas as gpd
import matplotlib.pyplot as plt
from shapely import make_valid

RAW = Path(__file__).resolve().parents[1] / "data" / "raw" / "geosenegal"
OUT = Path(__file__).resolve().parents[1] / "data" / "derived" / "geosenegal_preview"
AOI = Path(__file__).resolve().parents[1] / "data" / "aoi" / "diattang.geojson"
TOPO = "Topo200K_ND-28-II_Ziguinchor_shp.zip"
OCCSOL = {y: f"occsol_{y}_ziguinchor_nd-28-ii.zip" for y in ("2015", "2020")}
WATER = "ressources_en_eau.zip"
COAST = "trait_de_cote.zip"


def read(zip_name, member):
    return gpd.read_file(f"zip://{RAW / zip_name}!{member}")


def valid(gdf):
    gdf = gdf.copy()
    gdf["geometry"] = gdf.geometry.apply(lambda g: g if g is None or g.is_valid else make_valid(g))
    return gdf


def topo_layer(name):
    with zipfile.ZipFile(RAW / TOPO) as z:
        member = next(n for n in z.namelist() if n.endswith(f"{name}.shp"))
    return read(TOPO, member)


def occsol(year):
    gdf = read(OCCSOL[year], f"occsol_{year}_ZIGUINCHOR_ND-28-II.shp")
    return valid(gdf.to_crs(32628))


def boreholes():
    return read(WATER, "RESSOURCES EN EAU/BD_PNADT_BS_FORAGES_P.shp").to_crs(32628)


def coastline():
    return read(COAST, "Trait_de_cote.shp").to_crs(32628)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    fig, axes = plt.subplots(1, 2, figsize=(16, 9), sharey=True)

    for ax, year in zip(axes, ("2015", "2020")):
        lc = occsol(year)
        lc.plot(column="NOM", categorical=True, legend=True, ax=ax, linewidth=0,
                legend_kwds={"loc": "lower left", "fontsize": 7})
        topo_layer("ND-28-II_HD_COURS_EAU_SIMPLE_L").to_crs(32628).plot(ax=ax, color="navy", linewidth=0.4)
        ax.set_title(f"Occupation du sol {year}, ND-28-II (scale not published)")
        ax.set_aspect("equal")

    ax = axes[0]
    boreholes_ = boreholes()
    boreholes_ = boreholes_.cx[305000:392000, 1364000:1438000]
    boreholes_.plot(ax=ax, color="red", markersize=6, label="boreholes")
    coastline().cx[305000:392000, 1364000:1438000].plot(ax=ax, color="black", linewidth=0.8)
    aoi = gpd.read_file(AOI).to_crs(32628)
    for ax in axes:
        aoi.boundary.plot(ax=ax, color="black", linewidth=3, zorder=5)
        aoi.boundary.plot(ax=ax, color="yellow", linewidth=1.5, zorder=6)
    fig.tight_layout()
    fig.savefig(OUT / "landcover_2015_2020.png", dpi=150)

    fig, ax = plt.subplots(figsize=(10, 10))
    topo_layer("ND-28-II_FO_COURBE_NIVEAU_L").to_crs(32628).plot(ax=ax, color="saddlebrown", linewidth=0.4)
    topo_layer("ND-28-II_FO_COURBE_BATHYMETRIQUE_L").to_crs(32628).plot(ax=ax, color="steelblue", linewidth=0.4)
    topo_layer("ND-28-II_TR_SEGMENT_ROUTIER_L").to_crs(32628).plot(ax=ax, color="grey", linewidth=0.6)
    topo_layer("ND-28-II_LA_LOCALITE_P").to_crs(32628).plot(ax=ax, color="black", markersize=3)
    ax.set_title("Topo 200K ND-28-II: contours, bathymetry, roads, localities (scale 1:200,000)")
    ax.set_aspect("equal")
    fig.savefig(OUT / "topo200k_base.png", dpi=150)
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
