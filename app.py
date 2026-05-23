import streamlit as st
import requests
import pandas as pd
import geopandas as gpd
import matplotlib.pyplot as plt
from io import StringIO
import json


STATISTIKAAMETI_API_URL = "https://andmed.stat.ee/api/v1/et/stat/RV032"

JSON_PAYLOAD_STR = """
{
  "query": [
    {
      "code": "Aasta",
      "selection": {
        "filter": "item",
        "values": [
          "2014",
          "2015",
          "2016",
          "2017",
          "2018",
          "2019",
          "2020",
          "2021",
          "2022",
          "2023"
        ]
      }
    },
    {
      "code": "Maakond",
      "selection": {
        "filter": "item",
        "values": [
          "39",
          "44",
          "49",
          "51",
          "57",
          "59",
          "65",
          "67",
          "70",
          "74",
          "78",
          "82",
          "84",
          "86",
          "37"
        ]
      }
    },
    {
      "code": "Sugu",
      "selection": {
        "filter": "item",
        "values": [
          "2",
          "3"
        ]
      }
    }
  ],
  "response": {
    "format": "csv"
  }
}
"""


@st.cache_data
def import_data():
    # Load statistical data from Statistikaamet API
    headers = {
        "Content-Type": "application/json"
    }

    parsed_payload = json.loads(JSON_PAYLOAD_STR)
    response = requests.post(
        STATISTIKAAMETI_API_URL,
        json=parsed_payload,
        headers=headers
    )

    if response.status_code == 200:
        text = response.content.decode("utf-8-sig")
        df = pd.read_csv(StringIO(text))
        return df
    else:
        st.error(f"Andmete laadimine ebaõnnestus. Status code: {response.status_code}")
        st.stop()


@st.cache_data
def import_geojson():
    # Load Estonian county geometry data
    gdf = gpd.read_file("maakonnad.geojson")
    return gdf


def prepare_data():
    # Merge statistical data with geographical data
    df = import_data()
    gdf = import_geojson()

    merged_data = gdf.merge(df, left_on="MNIMI", right_on="Maakond")

    merged_data["Loomulik iive"] = (
        merged_data["Mehed Loomulik iive"] +
        merged_data["Naised Loomulik iive"]
    )

    return merged_data


def plot_map(data, selected_year):
    # Create map for selected year
    year_data = data[data["Aasta"] == selected_year]

    fig, ax = plt.subplots(1, 1, figsize=(12, 8))

    year_data.plot(
        column="Loomulik iive",
        ax=ax,
        legend=True,
        cmap="viridis",
        edgecolor="black",
        legend_kwds={"label": "Loomulik iive"}
    )

    ax.set_title(f"Loomulik iive maakonniti aastal {selected_year}", fontsize=16)
    ax.axis("off")

    return fig


st.set_page_config(
    page_title="Loomulik iive Eestis",
    layout="wide"
)

st.title("Loomulik iive Eesti maakondades")
st.write(
    "See töölaud näitab loomulikku iivet Eesti maakondades aastatel 2014–2023."
)

merged_data = prepare_data()

years = sorted(merged_data["Aasta"].unique())

selected_year = st.sidebar.selectbox(
    "Vali aasta",
    years,
    index=len(years) - 1
)

st.subheader(f"Aasta: {selected_year}")

fig = plot_map(merged_data, selected_year)
st.pyplot(fig)

with st.expander("Näita andmeid"):
    st.dataframe(
        merged_data[merged_data["Aasta"] == selected_year][
            ["Maakond", "Aasta", "Mehed Loomulik iive", "Naised Loomulik iive", "Loomulik iive"]
        ]
    )