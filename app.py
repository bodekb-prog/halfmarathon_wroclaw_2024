import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import plotly.express as px
from datetime import datetime

#  Wielkość czcionki
FONT_SIZE = 9

# Ustawienia strony
st.set_page_config(page_title="Analiza Półmaratonu 2024", layout="wide")
sns.set_theme(style="whitegrid")

@st.cache_data
def load_data():
    df = pd.read_csv("halfmarathon_wroclaw_2024__final.csv", sep=";")
    current_year = datetime.now().year
    df["Wiek"] = current_year - df["Rocznik"]
    df["Czas_delta"] = pd.to_datetime(df["Czas"], format="%H:%M:%S", errors="coerce").dt.time
    df["minuty"] = df["Czas_delta"].apply(lambda x: x.hour * 60 + x.minute + x.second / 60 if pd.notnull(x) else 0)
    return df

df_raw = load_data()

# Funkcji czyszcząca filtry
def clear_filters():
    st.session_state.name = ""
    st.session_state.countries = []
    st.session_state.age = []
    st.session_state.gender = "Wszyscy"

st.title("Analiza Półmaratonu Wrocławskiego 2024")

with st.sidebar:
    st.header("Filtry")
    st.text_input("Podaj imię zawodnika", key="name")
    st.multiselect("Wybierz kraj", sorted(df_raw["Kraj"].dropna().unique()), key="countries")
    st.multiselect("Wybierz kategorię wiekową", sorted(df_raw["Kategoria wiekowa"].dropna().unique()), key="age")
    st.radio("Wybierz płeć", ["Wszyscy", "Mężczyźni", "Kobiety"], key="gender")
    
    st.divider()
    st.button("Wyczyść wszystkie filtry", on_click=clear_filters)

# Logika filtrowania
df = df_raw.copy()
if st.session_state.get("name"): df = df[df["Imię"].str.contains(st.session_state.name, case=False, na=False)]
if st.session_state.get("countries"): df = df[df["Kraj"].isin(st.session_state.countries)]
if st.session_state.get("age"): df = df[df["Kategoria wiekowa"].isin(st.session_state.age)]
if st.session_state.get("gender") == "Mężczyźni": df = df[df["Płeć"] == "M"]
elif st.session_state.get("gender") == "Kobiety": df = df[df["Płeć"] == "K"]

if df.empty:
    st.warning("Brak danych.")
else:
    tab1, tab2, tab3 = st.tabs(["📊 Podgląd danych", "🔍 Eksploracja i Porównania", "📈 Wykresy"])

    with tab1:
        c0, c1, c2 = st.columns(3)
        c0.metric("Liczba zawodników", len(df))
        c1.metric("Liczba mężczyzn", len(df[df["Płeć"] == "M"]))
        c2.metric("Liczba kobiet", len(df[df["Płeć"] == "K"]))
        st.divider()
        st.dataframe(df, use_container_width=True, height=800)

    with tab2:
        st.header("🔍 Eksploracja i Porównania")
        
        # 1. Porównanie czasów w zależności od płci
        st.subheader("Średni czas w zależności od płci")
        
        gender_df = df.copy()
        gender_df["Płeć"] = gender_df["Płeć"].replace({"M": "Mężczyźni", "K": "Kobiety"})
        gender_avg = gender_df.groupby("Płeć")["minuty"].mean().reset_index()

        fig_g, ax_g = plt.subplots(figsize=(4, 3))
        sns.barplot(data=gender_avg, x="Płeć", y="minuty", palette="viridis", ax=ax_g, hue="Płeć", legend=False)
        
        ax_g.set_xlabel("", fontsize=FONT_SIZE)
        ax_g.set_ylabel("Średni czas (min)", fontsize=FONT_SIZE)
        ax_g.tick_params(axis='both', which='major', labelsize=FONT_SIZE)
        
        plt.xticks(rotation=0) 
        st.pyplot(fig_g, use_container_width=False)
        
        # 2. Top 5 zawodników
        st.subheader("🏆 Szybki podgląd Top 5 zawodników")
        top_cols = ["Miejsce", "Imię", "Nazwisko", "Kraj", "Czas"]
        st.dataframe(df.sort_values("Miejsce")[top_cols].head(5), 
                     use_container_width=True, 
                     hide_index=True)
                     
        # 3. Dodatkowy, unikalny widok: Filtrowanie kategorii
        st.subheader("Analiza kategorii wiekowej")
        selected_cat = st.selectbox("Wybierz kategorię do sprawdzenia:", sorted(df["Kategoria wiekowa"].dropna().unique()))
        cat_data = df[df["Kategoria wiekowa"] == selected_cat]
        st.write(f"Liczba zawodników w tej kategorii: {len(cat_data)}")
        st.dataframe(cat_data[["Imię", "Nazwisko", "Czas"]].sort_values("Czas"), height=300)

    with tab3:
        st.header("Pochodzenie zawodników")
        total_count = len(df)
        poland_count = len(df[df["Kraj"] == "POL"])
        poland_pct = (poland_count / total_count) * 100
        st.write(f"**Polska:** {poland_count} zawodników (**{poland_pct:.1f}%** wszystkich uczestników).")
        
        df_rest = df[df["Kraj"] != "POL"]
        if not df_rest.empty:
            gdf = df_rest.groupby("Kraj").size().reset_index(name="Liczba").sort_values("Liczba", ascending=False)
            fig, ax = plt.subplots(figsize=(10, 5))
            sns.barplot(data=gdf.head(15), y="Kraj", x="Liczba", palette="magma", hue="Kraj", legend=False)
            
            # --- PRECYZYJNA KONTROLA CZCIONEK ---
            ax.set_title("Top 15 nacji (poza Polską)", fontsize=FONT_SIZE + 2)
            ax.set_xlabel("Liczba zawodników", fontsize=FONT_SIZE)
            ax.set_ylabel("Kraj", fontsize=FONT_SIZE)
            
            # tick_params ustawia wielkość liczb i napisów na obu osiach
            ax.tick_params(axis='x', labelsize=FONT_SIZE)
            ax.tick_params(axis='y', labelsize=FONT_SIZE)
            # ------------------------------------
            
            st.pyplot(fig)

        st.header("Czas a wiek zawodników")
        plot_df = df[(df["Wiek"] >= 15) & (df["Wiek"] <= 100) & (df["minuty"] > 0)]
        fig, ax = plt.subplots(figsize=(10, 5))
        sns.scatterplot(data=plot_df, x="Wiek", y="minuty", hue="Płeć", ax=ax, alpha=0.6)
        ax.set_xlabel("Wiek", fontsize=FONT_SIZE)
        ax.set_ylabel("Minuty", fontsize=FONT_SIZE)
        ax.tick_params(axis='both', labelsize=FONT_SIZE)
        st.pyplot(fig)

        st.header("Histogram czasu")
        fig2, ax2 = plt.subplots(figsize=(10, 5))
        sns.histplot(df[df["minuty"] > 0]["minuty"], kde=True, ax=ax2, color="green")
        ax2.set_ylabel("Liczba zawodników", fontsize=FONT_SIZE)
        ax2.set_xlabel("Minuty", fontsize=FONT_SIZE)
        ax2.tick_params(axis='both', labelsize=FONT_SIZE)
        st.pyplot(fig2)
        
        st.header("Macierz korelacji")
        fig3, ax3 = plt.subplots(figsize=(10, 5.5))
        sns.heatmap(df.select_dtypes(include=['number']).corr(), annot=True, fmt=".1f", cmap="coolwarm", ax=ax3, annot_kws={"size": FONT_SIZE-2})
        ax3.tick_params(axis='both', labelsize=FONT_SIZE)
        st.pyplot(fig3)