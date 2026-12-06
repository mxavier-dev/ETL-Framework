import sqlite3
from pathlib import Path

from src.loaders.loader import Loader

SQL_TYPES = {
    "str": "TEXT",
    "string": "TEXT",
    "text": "TEXT",
    "tinyint": "INTEGER",
    "smallint": "INTEGER",
    "int": "INTEGER",
    "bigint": "INTEGER",
    "integer": "INTEGER",
    "float": "REAL",
    "real": "REAL",
    "double": "REAL",
    "bool": "BOOLEAN",
    "boolean": "BOOLEAN",
    "bit": "BOOLEAN",
}


def dynamic_table(schema) -> str:
    columns = []
    for field, config in schema.items():
        columns.append(f"{field} {SQL_TYPES.get(config['type'].lower())}")

    return ", ".join(columns)


def new_data_duplicity_conflict_column(new_data, conflict_columns):
    if not conflict_columns:
        return

    viewed_data = []
    for line in new_data:
        for c_column in conflict_columns:
            if line[c_column] is None:
                raise ValueError(
                    "Value in transformed data cannot be a conflict column and None"
                )

            if line[c_column] in viewed_data:
                raise ValueError(
                    "The conflict columns of new data has duplicity, cannot upsert"
                )

            viewed_data.append(line[c_column])


def pk_or_unique_column_upsert(cursor, table_name, conflict_columns) -> bool:
    primary_key = cursor.execute(f"PRAGMA table_info({table_name})").fetchall()
    if any(pk > 0 for *_, pk in primary_key):
        primary_key = True
    else:
        primary_key = False

    indexes = cursor.execute(f"PRAGMA index_list({table_name})").fetchall()
    if not indexes:
        indexes = False
    else:
        unique_bool = []
        for _, idx_name, unique_flag, *_ in indexes:
            if unique_flag == 1:
                for row in cursor.execute(f"PRAGMA index_info({idx_name})"):
                    if row[2] not in conflict_columns:
                        unique_bool.append(False)
                    else:
                        unique_bool.append(True)

        indexes = bool(any(unique_bool))

    return bool(any([indexes, primary_key]))


class SQLiteLoader(Loader):
    def load(self, data, destination, schema, write_options):
        path = destination["path"]
        table_name = destination["table"]
        write_mode = write_options["mode"]
        conflict_columns = write_options.get("conflict_columns")

        if not Path(path).is_dir():
            raise ValueError(f'The path "{path}" is not a directory')

        new_data_duplicity_conflict_column(data, conflict_columns)

        with sqlite3.connect(f"{path}/data_transformed.db") as conn:
            cursor = conn.cursor()

            column_and_type = dynamic_table(schema)
            unique_columns = (
                f", UNIQUE({', '.join(conflict_columns)})"
                if conflict_columns is not None
                else ""
            )
            query = f"""CREATE TABLE IF NOT EXISTS {table_name} (
                    {column_and_type} {unique_columns})"""
            cursor.execute(query)

            columns = ", ".join([*schema])
            placeholders = ", ".join(["?"] * len(schema))

            match write_mode:
                case "append":
                    query = (
                        f"INSERT INTO {table_name} ({columns}) VALUES ({placeholders})"
                    )
                case "overwrite":
                    cursor.execute(f"DELETE FROM {table_name}")
                    query = (
                        f"INSERT INTO {table_name} ({columns}) VALUES ({placeholders})"
                    )
                case "upsert":
                    if pk_or_unique_column_upsert(cursor, table_name, conflict_columns):
                        exclusions = ", ".join(
                            [f"{field} = excluded.{field}" for field in schema]
                        )
                        query = f"""
                            INSERT INTO {table_name} ({columns}) VALUES ({placeholders})
                            ON CONFLICT({", ".join(conflict_columns)}) DO UPDATE SET
                                {exclusions}
                            """
                    else:
                        raise ValueError(
                            "The columns of conflict don't have PRIMARY KEY or UNIQUE constraint"
                        )

            for line in data:
                values = [line[field] for field in schema]
                cursor.execute(query, values)
