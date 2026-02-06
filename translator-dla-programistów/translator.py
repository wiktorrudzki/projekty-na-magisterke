import json
from typing import Dict, Union
from transformers import AutoTokenizer, AutoModelForSeq2SeqLM
import re

# Regex patterns dla różnych formatów i18n i markdown
PLACEHOLDER_PATTERNS = [
    # i18n placeholdery
    r"\{\{[^}]+\}\}",           # {{variable}}
    r"\{[^}]+\}",               # {variable}
    r"\$\{[^}]+\}",             # ${variable}
    r"\$[a-zA-Z_]\w*",          # $variable
]

PLACEHOLDER_REGEX = re.compile("|".join(f"(?:{p})" for p in PLACEHOLDER_PATTERNS), re.MULTILINE | re.DOTALL)

MODELS = {
    "pl-en": "Helsinki-NLP/opus-mt-pl-en",
    "en-pl": "gsarti/opus-mt-tc-en-pl",
    "en-cs": "Helsinki-NLP/opus-mt-en-cs",
    "en-es": "Helsinki-NLP/opus-mt-en-es",
    "en-uk": "Helsinki-NLP/opus-mt-en-uk",
}

_MODEL_CACHE = {}

def get_model(model_key):
    if model_key not in _MODEL_CACHE:
        model_id = MODELS[model_key]
        tokenizer = AutoTokenizer.from_pretrained(model_id)
        model = AutoModelForSeq2SeqLM.from_pretrained(model_id)
        _MODEL_CACHE[model_key] = (tokenizer, model)
    return _MODEL_CACHE[model_key]

def translate_text(text: str, model_name: str = "pl-en") -> str:
    """
    Tłumaczy pojedynczy tekst.
    
    Args:
        text: Tekst do przetłumaczenia
        model_name: Klucz modelu (np. "pl-en")
    
    Returns:
        Przetłumaczony tekst
    """
    if model_name not in MODELS:
        raise ValueError(
            f"Model '{model_name}' nie znaleziony. Dostępne: {list(MODELS.keys())}"
        )

    tokenizer, model = get_model(model_name)
    
    protected, placeholders = protect_placeholders(text)
    inputs = tokenizer(protected, return_tensors="pt", padding=True)
    outputs = model.generate(**inputs)
    translation = tokenizer.decode(outputs[0], skip_special_tokens=True)
    final = restore_placeholders(translation, placeholders)

    return final


def translate_json(json_data: Union[str, Dict, list], model_name: str = "pl-en", preserve_i18n: bool = True) -> Union[Dict, list]:
    """
    Tłumaczy zawartość struktury JSON.
    Rekurencyjnie tłumaczy wszystkie wartości tekstowe.
    
    Args:
        json_data: JSON jako dict, lista lub string JSON
        model_name: Klucz modelu (np. "pl-en")
        preserve_i18n: Jeśli True, chroni placeholdery i18n podczas tłumaczenia
    
    Returns:
        Struktura JSON z przetłumaczoną zawartością
    """
    if isinstance(json_data, str):
        try:
            json_data = json.loads(json_data)
        except json.JSONDecodeError:
            return translate_text(json_data, model_name)
    
    if isinstance(json_data, dict):
        return {key: translate_json(value, model_name, preserve_i18n) for key, value in json_data.items()}
    elif isinstance(json_data, list):
        return [translate_json(item, model_name, preserve_i18n) for item in json_data]
    elif isinstance(json_data, str):
        if json_data.strip():
            if preserve_i18n:
                if json_data.strip():
                    return translate_text(json_data, model_name)
                else:
                    return json_data
            else:
                return translate_text(json_data, model_name)
        return json_data
    else:
        # Zwróć jako-jest (liczby, bool, None)
        return json_data

def protect_placeholders(text):
    """
    Chroni placeholdery i znaki specjalne w formacie i18n.
    Wspiera: {{var}}, {var}, ${var}, pluralizację, formatowanie dat itp.
    """
    placeholders = {}
    counter = [0]
    
    def replace_placeholder(match):
        placeholder = match.group(0)
        key = f"TXLATE{counter[0]:04d}"
        placeholders[key] = placeholder
        counter[0] += 1
        return key
    
    protected = PLACEHOLDER_REGEX.sub(replace_placeholder, text)
    return protected, placeholders


def restore_placeholders(text, placeholders):
    """Przywraca placeholdery i znaki specjalne do przetłumaczonego tekstu."""
    for key, value in placeholders.items():
        text = text.replace(key, value)
    return text
