NODE_NAME_MAX_LENGTH = 100

# DECIMAL(12, 3): exact arithmetic, so totals never drift (23.4, not 23.400000000000002).
LATENCY_MAX_DIGITS = 12
LATENCY_DECIMAL_PLACES = 3

# GraphState is a single-row table; this is its primary key.
GRAPH_STATE_PK = 1
