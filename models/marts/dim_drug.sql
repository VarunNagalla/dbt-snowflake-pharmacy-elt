select ndc_code, drug_name, therapeutic_class, is_generic, is_maintenance
from {{ ref('drug_reference') }}
