from src.config.read_json import read_json
from src.config.config_validator import validate_config
from src.config.schema_validator import validate_schema
from src.factories.extractor_factory import create_extractor
from src.factories.loader_factory import create_loader
from src.transform.Transformer import Transformer
from utils.logger import logger

class Pipeline:
    def __init__(self, config: str):

            config = read_json(config)
            validate_config(config)

            self.schema = read_json(f'schemas/{config["schema"]}.json')
            validate_schema(self.schema)

            self.conflict_columns = config['write_options'].get('conflict_columns')
            if (self.conflict_columns is not None and
                not all(d in [*self.schema] for d in self.conflict_columns)):
                   raise ValueError(
                          'All fields in "conflict_columns" has to be on schema file'
                   )

            self.extractor = create_extractor(config['extractor'])
            self.source = config['source']
            self.loader = create_loader(config['loader'])
            self.destination = config['destination']
            self.write_options = config['write_options']

            self.transformer = Transformer()
            self.remove_duplicates = config.get('remove_duplicates')


    def run(self):

            logger.info('Pipeline started')
            logger.info(f'Extracting data from "{self.source}"')

            data = self.extractor.extract(self.source)
            logger.info(f'Extracted {len(data)} records')

            logger.info('Transforming data')
            transformed = self.transformer.transform(data, self.schema, self.remove_duplicates)

            logger.info(f'Loading data into "{self.destination["path"]}"')
            self.loader.load(transformed, self.destination, self.schema, self.write_options)

            logger.info(f'Loaded {len(transformed)} records')
            logger.info('Pipeline finished')
