from config.loader import load_yaml_config
from config.validator import  validate_config
    
CONFIG=load_yaml_config()
validate_config(CONFIG)


