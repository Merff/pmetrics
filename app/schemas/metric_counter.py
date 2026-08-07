from pydantic import BaseModel

# {ts: {client_uuid: {pool_id: {metric_name: count}}}}
MetricCountersPayload = dict[str, dict[str, dict[str, dict[str, int]]]]


class MetricCountersInserted(BaseModel):
    inserted: int
