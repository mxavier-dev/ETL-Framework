import pytest
import sqlite3
from pathlib import Path

from src.loaders.SQLiteLoader import SQLiteLoader

@pytest.fixture
def db_connection():

    def _db_cursor(path, query):
        path = path['path']
        with sqlite3.connect(f'{path}/data_transformed.db') as conn:
            cursor = conn.cursor()
            cursor.execute(query)
            result = []
            for line in cursor:
                result.append(line)

        return result

    return _db_cursor

@pytest.fixture
def valid_data_schema():
    schema = {
        'id': {
            'type': 'int'
        },
        'name': {
            'type': 'str'
        },
        'age': {
            'type': 'int'
        }
    }

    data = [
        {'id': 1, 'name': 'some', 'age': 2},
        {'id': 2, 'name': 'one', 'age': 5}
    ]

    return data, schema

@pytest.fixture
def path_temp(tmp_path):
    path = tmp_path / 'datas'
    path.mkdir()

    return path

def test_database_is_created(valid_data_schema, path_temp):
    data, schema = valid_data_schema
    path = {
        'path': path_temp,
        'table': 'tables'
    }

    SQLiteLoader().load(data, path, schema, {'mode': 'append'})

    assert Path(f'{path["path"]}/data_transformed.db').exists()

def test_table_is_created(valid_data_schema, path_temp, db_connection):
    data, schema = valid_data_schema
    path = {
        'path': path_temp,
        'table': 'tables'
    }


    SQLiteLoader().load(data, path, schema, {'mode': 'append'})

    result = db_connection(
        path,
        '''
        SELECT name FROM sqlite_master
        WHERE type="table" and name="tables"
        '''
    )

    assert result == [('tables',)]

def test_load_respects_schema_types(valid_data_schema, path_temp, db_connection):
    data, schema = valid_data_schema
    path = {
        'path': path_temp,
        'table': 'tables'
    }

    SQLiteLoader().load(data, path, schema, {'mode': 'append', 'conflict_columns': ['id']})

    result = db_connection(path, 'PRAGMA table_info(tables)')

    assert result[0][1:3] == ('id', 'INTEGER')
    assert result[1][1:3] == ('name', 'TEXT')
    assert result[2][1:3] == ('age', 'INTEGER')

def test_load_empty_data(valid_data_schema, path_temp, db_connection):
    data, schema = valid_data_schema
    path = {
        'path': path_temp,
        'table': 'tables'
    }

    data = []

    SQLiteLoader().load(data, path, schema, {'mode': 'append'})

    result = db_connection(path, 'SELECT * FROM tables')

    assert result == []

def test_load_preserves_all_rows(valid_data_schema, path_temp, db_connection):
    data, schema = valid_data_schema
    path = {
        'path': path_temp,
        'table': 'tables'
    }

    SQLiteLoader().load(data, path, schema, {'mode': 'append'})

    result = db_connection(path, 'SELECT * FROM tables')

    assert result[0] == (1, 'some', 2)
    assert result[1] == (2, 'one', 5)

def test_load_preserves_null_values(valid_data_schema, path_temp, db_connection):
    data, schema = valid_data_schema
    path = {
        'path': path_temp,
        'table': 'tables'
    }

    data[0]['name'] = None

    SQLiteLoader().load(data, path, schema, {'mode': 'append'})

    result = db_connection(path, 'SELECT * FROM tables WHERE name IS NULL')

    assert None in result[0]

def test_invalid_destination():
    path = {
        'path': 'invalid_path',
        'table': 'tables'
    }
    with pytest.raises(ValueError, match='is not a directory'):
        SQLiteLoader().load([], path, 'schema', {'mode': 'append'})

def test_load_to_file_path(path_temp):
    file = path_temp / 'file.csv'
    path = {
        'path': file,
        'table': 'tables'
    }

    with pytest.raises(ValueError, match='is not a directory'):
        SQLiteLoader().load([], path, 'schema', {'mode': 'append'})

def test_write_mode_append(valid_data_schema, path_temp, db_connection):
    data, schema = valid_data_schema
    write_options = {
        'mode': 'append'
    }
    path = {
        'path': path_temp,
        'table': 'tables'
    }

    SQLiteLoader().load(data, path, schema, write_options)
    result1 = db_connection(path, 'SELECT * FROM tables')

    data2 = [
        {'id': 3, 'name': 'someone', 'age': 25}
    ]
    SQLiteLoader().load(data2, path, schema, write_options)
    result2 = db_connection(path, 'SELECT * FROM tables')

    assert len(result2) > len(result1)
    assert result2[2] == (3, 'someone', 25)

def test_write_mode_overwrite(valid_data_schema, path_temp, db_connection):
    data, schema = valid_data_schema
    write_options = {
        'mode': 'overwrite'
    }
    path = {
        'path': path_temp,
        'table': 'tables'
    }

    SQLiteLoader().load(data, path, schema, write_options)
    result1 = db_connection(path, 'SELECT * FROM tables')

    data2 = [
        {'id': 3, 'name': 'someone', 'age': 25}
    ]

    SQLiteLoader().load(data2, path, schema, write_options)
    result2 = db_connection(path, 'SELECT * FROM tables')

    assert result2 == [(3, 'someone', 25)]
    assert len(result2) < len(result1)

def test_write_mode_upsert_with_one_conflict_columns(valid_data_schema, path_temp, db_connection):
    data, schema = valid_data_schema
    write_options = {
        'mode': 'upsert',
        'conflict_columns': ['id']
    }
    path = {
        'path': path_temp,
        'table': 'tables'
    }

    SQLiteLoader().load(data, path, schema, write_options)
    result1 = db_connection(path, 'SELECT * FROM tables')

    data2 = [
        {'id': 1, 'name': 'some', 'age': 25}, # One conflict(id) = upsert "name" and "age"
        {'id': 3, 'name': 'someone', 'age': 120} # Without conflict = append
    ]

    SQLiteLoader().load(data2, path, schema, write_options)
    result2 = db_connection(path, 'SELECT * FROM tables')

    assert result1[0][2] != result2[0][2]
    assert result2[0] == (1, 'some', 25)
    assert result2[2] == (3, 'someone', 120)

def test_write_mode_upsert_with_more_than_one_conflict_columns(valid_data_schema, path_temp, db_connection):
    data, schema = valid_data_schema
    write_options = {
        'mode': 'upsert',
        'conflict_columns': ['id', 'name']
    }
    path = {
        'path': path_temp,
        'table': 'tables'
    }

    SQLiteLoader().load(data, path, schema, {'mode': 'append', 'conflict_columns': ['id', 'name']})
    result1 = db_connection(path, 'SELECT * FROM tables')

    data2 = [
        {'id': 1, 'name': 'some', 'age': 25}, # two conflicts (id, name) = upsert "age"
        {'id': 6, 'name': 'someone', 'age': 120} # without conflict = append
    ]

    SQLiteLoader().load(data2, path, schema, write_options)
    result2 = db_connection(path, 'SELECT * FROM tables')

    assert result1[0:2] != result2[0:2]
    assert result2[0:2] == [(1, 'some', 25), (2, 'one', 5)]
    assert result2[2] == (6, 'someone', 120)

def test_new_data_conflict_column_has_none(valid_data_schema, path_temp):
    data, schema = valid_data_schema
    write_options = {
            'mode': 'upsert',
            'conflict_columns': ['id']
        }
    path = {
        'path': path_temp,
        'table': 'tables'
    }

    data[0]['id'] = None

    with pytest.raises(ValueError, match='cannot be a conflict column and None'):
        SQLiteLoader().load(data, path, schema, write_options)

def test_new_data_conflict_column_has_duplicity(valid_data_schema, path_temp):
    data, schema = valid_data_schema
    write_options = {
            'mode': 'upsert',
            'conflict_columns': ['id']
        }

    path = {
        'path': path_temp,
        'table': 'tables'
    }

    SQLiteLoader().load(data, path, schema, write_options)

    data2 = [
        {'id': 1, 'name': 'ap', 'age': 25},
        {'id': 1, 'name': 'other', 'age': 20}
    ]

    with pytest.raises(ValueError, match='new data has duplicity'):
        SQLiteLoader().load(data2, path, schema, write_options)

def test_write_mode_upsert_without_primary_key_or_unique_in_existent_table(valid_data_schema, path_temp):
    data, schema = valid_data_schema

    path = {
        'path': path_temp,
        'table': 'tables'
    }

    SQLiteLoader().load(data, path, schema, {'mode': 'append'})

    with pytest.raises(ValueError, match="don't have PRIMARY KEY or UNIQUE constraint"):
        SQLiteLoader().load(data, path, schema, {'mode': 'upsert', 'conflict_columns': ['id']})


