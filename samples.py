import json
from test_api import example, two, yes

samples = [
    example(s, s)
    for s in [yes, two, "ACCESO CERRADO", "SENTIDO CONTRARIO", "BUS-VAO ABIERTO"]
]
print(
    json.dumps(
        {s.status: s.model_dump(mode="json") for s in samples},
        ensure_ascii=False,
        indent=2,
    )
)
