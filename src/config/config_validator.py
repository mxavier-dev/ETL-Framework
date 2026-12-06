from src.factories.extractor_factory import EXTRACTORS
from src.factories.loader_factory import LOADERS
from pathlib import Path

CONFIG_FIELDS = [
    "extractor",
    "source",
    "schema",
    "loader",
    "destination",
    "write_options"
]

SUPPORTED_WRITE_OPTIONS = {
    "csv": ['append', 'overwrite'],
    "sqlite": ['append', 'overwrite', 'upsert']
}

def validate_config(config):
    for field in CONFIG_FIELDS:
        if field not in config:
            raise ValueError(
                f'The configuration file is missing field "{field}"'
            )

        if not config[field]:
            raise ValueError(
                f'The configuration field "{field}" cannot be empty'
            )

    if not isinstance(config['destination'], dict):
        raise ValueError(
            'The "destination" field has to be a dictionary'
        )

    if not all(d in ['path', 'table'] for d in [*config['destination']]):
        raise ValueError(
            'Invalid field in "destination", the valid ones is: "path", "table"'
        )

    if not 'path' in [*config['destination']]:
        raise ValueError(
            'Field destination must have "path" field'
        )

    if not isinstance(config['write_options'], dict):
        raise ValueError(
            'The "write_options" field has to be a dictionary'
        )

    if not all(d in ['mode', 'conflict_columns'] for d in [*config['write_options']]):
        raise ValueError(
            'Invalid field in "write_options", the valid one is: "mode", "conflict_columns"'
        )

    if not 'mode' in [*config['write_options']]:
        raise ValueError(
            'Field write_options must have "mode" field'
        )

    if config['loader'] == 'csv':
        if config['write_options']['mode'] not in SUPPORTED_WRITE_OPTIONS['csv']:
            raise ValueError(
                f'For loader in csv, write mode has to be one in {SUPPORTED_WRITE_OPTIONS["csv"]}'
            )

    if config['loader'] == 'sqlite':
        if config['write_options']['mode'] not in SUPPORTED_WRITE_OPTIONS['sqlite']:
            raise ValueError(
                f'For loader in csv, write mode has to be one in {SUPPORTED_WRITE_OPTIONS["sqlite"]}'
            )

        if config['write_options']['mode'] == 'upsert':
            conflict_columns = config['write_options'].get('conflict_columns')

            if not conflict_columns:
                raise ValueError(
                    'For write mode upsert, field "conflict_columns" is necessary'
                )

            if not isinstance(conflict_columns, list):
                raise ValueError(
                    'The "conflict_columns" field has to be a list'
                )

            if not all(isinstance(d, str) for d in conflict_columns):
                raise ValueError(
                    'All datas in "conflict_columns" has to be strings'
                )

        if not config['destination'].get('table'):
            raise ValueError(
                'For SQLite loader the "table" field is necessary'
            )

        if not isinstance(config['destination']['table'], str):
            raise ValueError(
                "The table field has to be a string"
            )

    if config['extractor'] not in EXTRACTORS:
        raise ValueError(
            f'Unsupported extractor "{config["extractor"]}"'
        )

    if config['loader'] not in LOADERS:
        raise ValueError(
            f'Unsupported loader "{config["loader"]}"'
        )

    if 'remove_duplicates' in config:
        if not isinstance(config['remove_duplicates'], bool):
            raise ValueError(
                'The configuration field "remove_duplicates" has to be boolean (true or false)'
            )

    if not Path(f'schemas/{config["schema"]}.json').exists():
        raise FileNotFoundError(
            f'Schema "{config["schema"]}" not found'
        )

