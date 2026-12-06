"""Load the Hugging Face Zomato restaurant dataset."""

from __future__ import annotations

import pandas as pd
from datasets import load_dataset

from src.config import get_settings


def load_raw_dataset(dataset_id: str | None = None) -> pd.DataFrame:
    dataset_id = dataset_id or get_settings().hf_dataset_id
    ds = load_dataset(dataset_id, split="train")
    return ds.to_pandas()
