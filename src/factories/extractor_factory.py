from src.extractors.api_extractor import APIExtractor
from src.extractors.csv_extractor import CSVExtractor
from src.extractors.json_extractor import JSONExtractor

EXTRACTORS = {"csv": CSVExtractor, "api": APIExtractor, "json": JSONExtractor}


def create_extractor(extractor_type) -> object:
    extractor = EXTRACTORS.get(extractor_type)

    if extractor is None:
        raise ValueError(f'Extractor "{extractor_type}" is not supported')

    return extractor()
