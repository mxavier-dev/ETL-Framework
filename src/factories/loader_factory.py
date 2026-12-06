from src.loaders.csv_loader import CSVLoader
from src.loaders.sqlite_loader import SQLiteLoader

LOADERS = {"csv": CSVLoader, "sqlite": SQLiteLoader}


def create_loader(loader_type) -> object:
    loader = LOADERS.get(loader_type)

    if loader is None:
        raise ValueError(f'Loader "{loader_type}" is not supported')

    return loader()
