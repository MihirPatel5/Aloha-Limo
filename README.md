## Development Setup
1. Python 3.12
1. Install poetry
2. Clone project
3. Use poetry to install packages
4. All pythong commands should run with poetry like `poetry run python ...`, eg; `poetry run python manage.py runserver`


## Coolify Deploy
- Manually add the nginx default.conf content with file mount

## Useful Commands
- dumpdata - Dump data into a JSON file
```
python manage.py dumpdata --indent=2 > fixtures/data.json

# dumpdata with app name
python manage.py dumpdata <app_name>.<model_name> --indent=2 > fixtures/data.json

# exclude model
python manage.py dumpdata app_name --exclude=app_name.model_name --indent=2 > fixtures/data.json

# example
python manage.py dumpdata rides --exclude=rides.setting --indent=2 > fixtures/rides_data.json
```
- loaddata - Load data from a JSON file
```
python manage.py loaddata fixtures/data.json

# loaddata with wildcard
python manage.py loaddata fixtures/*.json
```

- initialize_settings
```
python manage.py shell
from rides.settings_initializer import initialize_settings
initialize_settings()
```

- restart django server running in gunicorn in a docker container
```
docker restart <container_id>
```


## TOOLS
- convertcsv.com - convert csv to json and vice versa
