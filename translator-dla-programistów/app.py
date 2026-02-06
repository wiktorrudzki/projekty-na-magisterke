import streamlit as st
import json
from translator import translate_json, MODELS

st.set_page_config(page_title="Translator dla Programistów", layout="wide")

st.write("# 🌍 Translator dla Programistów")
st.write("Tłumacz pliki JSON na inne języki (z obsługą i18n)")

with st.sidebar:
    st.write("## Ustawienia")
    model_pair = st.selectbox(
        "Wybierz parę języków",
        options=list(MODELS.keys()),
        index=0,
        help="Wybierz kierunek tłumaczenia"
    )
    
    preserve_i18n = st.checkbox(
        "🛡️ Chroń placeholdery i18n",
        value=True,
        help="Chroni {{variable}}, {var}, ${var} i inne placeholdery"
    )
    
    st.info("""
    **Wspierane formaty i18n:**
    - `{{variable}}`
    - `{variable}`
    - `${variable}`
    - `$variable`
    - Pluralizacja
    - Formatowanie dat
    """)

textTab, fileTab = st.tabs(["JSON tekst", "Plik JSON"])

with textTab:
    st.write("### Wklej JSON bezpośrednio")
    
    input_json = st.text_area(
        "JSON wejściowy",
        value='{"title": "Tytuł", "description": "Przykładowy opis. [Przeczytaj więcej](https://help.com)"}',
        height=200
    )
    
    if st.button("Przetłumacz", key="translate_text"):
        try:
            data = json.loads(input_json)
            
            with st.spinner(f"Tłumaczę na {model_pair}..."):
                translated = translate_json(data, model_pair, preserve_i18n=preserve_i18n)
            
            st.success("✅ Tłumaczenie zakończone!")
            st.write("#### Rezultat:")
            st.json(translated)
            
            result_str = json.dumps(translated, ensure_ascii=False, indent=2)
            st.download_button(
                label="📥 Pobierz JSON",
                data=result_str,
                file_name="translated.json",
                mime="application/json"
            )
            
        except json.JSONDecodeError as e:
            st.error(f"❌ Błąd parsowania JSON: {e}")
        except Exception as e:
            st.error(f"❌ Błąd tłumaczenia: {e}")

with fileTab:
    st.write("### Załaduj plik JSON")
    
    uploaded_file = st.file_uploader(
        "Wybierz plik JSON",
        type="json"
    )
    
    if uploaded_file is not None:
        try:
            data = json.load(uploaded_file)
            
            st.write("#### Podgląd pliku:")
            st.json(data)
            
            if st.button("Przetłumacz plik", key="translate_file"):
                with st.spinner(f"Tłumaczę plik na {model_pair}..."):
                    translated = translate_json(data, model_pair, preserve_i18n=preserve_i18n)
                
                st.success("✅ Tłumaczenie zakończone!")
                st.write("#### Rezultat:")
                st.json(translated)
                
                # Opcja pobierania
                result_str = json.dumps(translated, ensure_ascii=False, indent=2)
                st.download_button(
                    label="📥 Pobierz przetłumaczony JSON",
                    data=result_str,
                    file_name=f"translated_{uploaded_file.name}",
                    mime="application/json"
                )
                
        except Exception as e:
            st.error(f"❌ Błąd: {e}")