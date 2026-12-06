import json
import pytest

from src.config.config_validator import validate_config

@pytest.fixture
def valid_config(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    schema_dir = tmp_path / 'schemas'
    schema_dir.mkdir()

    schema_file = schema_dir / 'example.json'
    schema_file.write_text(
        json.dumps({'id': {'type': 'int'}}),
        encoding='utf-8'
    )

    config = {
        "extractor": "csv",
        "source": "schemas/example.csv",
        "schema": "example",
        "loader": "csv",
        "destination": {
            "path": "data"
        },
        "write_options": {
            "mode": "append"
        }

    }
    return config

def test_base_config(valid_config):
    validate_config(valid_config)

@pytest.mark.parametrize('field',
                         ('extractor', 'source', 'schema',
                          'loader', 'destination', 'write_options'))
def test_missing_required_field(valid_config, field):
    config = valid_config
    config.pop(field)

    with pytest.raises(ValueError, match=field):
        validate_config(config)

@pytest.mark.parametrize('data', (None, '', 0, False))
@pytest.mark.parametrize('field',
                         ('extractor', 'source', 'schema',
                          'loader', 'destination', 'write_options'))
def test_missing_required_data(valid_config, field, data):
    config = valid_config
    config[field] = data

    with pytest.raises(ValueError, match=field):
        validate_config(config)

def test_unsupported_extractor(valid_config):
    config = valid_config
    config['extractor'] = 'xml'

    with pytest.raises(ValueError, match='Unsupported extractor'):
        validate_config(config)

def test_unsupported_loader(valid_config):
    config = valid_config
    config['loader'] = 'mongodb'

    with pytest.raises(ValueError, match='Unsupported loader'):
        validate_config(config)

def test_sqlite_loader_required_missing_field_table(valid_config):
    config = valid_config
    config['loader'] = 'sqlite'

    with pytest.raises(ValueError, match='table'):
        validate_config(config)

def test_sqlite_loader_with_valid_table_name(valid_config):
    config = valid_config
    config['loader'] = 'sqlite'
    config['destination']['table'] = 'table'

    validate_config(config)

@pytest.mark.parametrize('data',
                         (19, True, [2,1]))
def test_sqlite_loader_with_invalid_table_name(valid_config, data):
    config = valid_config
    config['loader'] = 'sqlite'
    config['destination']['table'] = data

    with pytest.raises(ValueError, match='string'):
        validate_config(config)

def test_schema_file_not_found(valid_config):
    config = valid_config
    config['schema'] = 'nonexistent'

    with pytest.raises(FileNotFoundError, match='Schema'):
        validate_config(config)

@pytest.mark.parametrize('data', (True, False))
def test_valid_remove_duplicate_field(valid_config, data):
    config = valid_config
    config['remove_duplicates'] = data

    validate_config(config)

@pytest.mark.parametrize('data', ('true', 'false', 1, 0, None))
def test_invalid_remove_duplicate_field(valid_config, data):
    config = valid_config
    config['remove_duplicates'] = data

    with pytest.raises(ValueError, match='remove_duplicates'):
        validate_config(config)

@pytest.mark.parametrize('write_mode', ('append', 'overwrite', 'upsert'))
def test_valid_write_mode_for_sql_loader(valid_config, write_mode):
    config = valid_config
    config['loader'] = 'sqlite'
    config['destination']['table'] = 'tables'
    config['write_options']['mode'] = write_mode
    config['write_options']['conflict_columns'] = ['id']

    validate_config(config)

@pytest.mark.parametrize('write_mode', ('append', 'overwrite'))
def test_valid_write_mode_for_file_loader(valid_config, write_mode):
    config = valid_config
    config['write_options']['mode'] = write_mode

    validate_config(config)

def test_invalid_write_mode_for_sql_loader(valid_config):
    config = valid_config
    config['loader'] = 'sqlite'
    config['destination']['table'] = 'tables'
    config['write_options']['mode'] = 'invalid_write_mode'

    with pytest.raises(ValueError, match='write mode has to be one'):
        validate_config(config)

def test_invalid_write_mode_for_file_loader(valid_config):
    config = valid_config
    config['write_options']['mode'] = 'invalid_write_mode'

    with pytest.raises(ValueError, match='write mode has to be one'):
        validate_config(config)

def test_destination_is_not_a_dictionary_raise_error(valid_config):
    config = valid_config
    config['destination'] = 'path'

    with pytest.raises(ValueError, match='has to be a dictionary'):
        validate_config(config)

def test_invalid_fields_for_destination_raise_error(valid_config):
    config = valid_config
    config['destination']['something'] = ''

    with pytest.raises(ValueError, match='Invalid field in "destination"'):
        validate_config(config)

def test_destination_field_without_path_field_raise_error(valid_config):
    config = valid_config
    del config['destination']['path']
    config['destination']['table'] = ''

    with pytest.raises(ValueError, match='destination must have "path" field'):
        validate_config(config)

def test_write_options_is_not_a_dictionary_raise_error(valid_config):
    config = valid_config
    config['write_options'] = 'path'

    with pytest.raises(ValueError, match='has to be a dictionary'):
        validate_config(config)

def test_invalid_fields_for_write_options_raise_error(valid_config):
    config = valid_config
    config['write_options']['something'] = ''

    with pytest.raises(ValueError, match='Invalid field in "write_options"'):
        validate_config(config)

def test_write_options_field_without_mode_field_raise_error(valid_config):
    config = valid_config
    del config['write_options']['mode']
    config['write_options']['conflict_columns'] = ''

    with pytest.raises(ValueError, match='write_options must have "mode"'):
        validate_config(config)

def test_upsert_mode_without_conflict_columns(valid_config):
    config = valid_config
    config['loader'] = 'sqlite'
    config['destination']['table'] = 'tables'
    config['write_options']['mode'] = 'upsert'

    with pytest.raises(ValueError, match='field "conflict_columns" is necessary'):
        validate_config(config)

def test_upsert_mode_but_conflitct_columns_is_not_a_list(valid_config):
    config = valid_config
    config['loader'] = 'sqlite'
    config['destination']['table'] = 'tables'
    config['write_options']['mode'] = 'upsert'
    config['write_options']['conflict_columns'] = 'id'

    with pytest.raises(ValueError, match='The "conflict_columns" field has to be a list'):
        validate_config(config)

def test_upsert_mode_but_conflitct_columns_have_invalid_data(valid_config):
    config = valid_config
    config['loader'] = 'sqlite'
    config['destination']['table'] = 'tables'
    config['write_options']['mode'] = 'upsert'
    config['write_options']['conflict_columns'] = [True, 123, 2.2, {'something'}]

    with pytest.raises(ValueError, match='"conflict_columns" has to be strings'):
        validate_config(config)
