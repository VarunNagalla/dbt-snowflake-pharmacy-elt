select
    trim(pharmacy_id) as pharmacy_id,
    pharmacy_type,
    state
from {{ source('raw', 'pharmacies') }}
