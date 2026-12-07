from prometheus_client import Counter
from strawberry.extensions import SchemaExtension

GRAPHQL_ERRORS = Counter("graphql_errors_total", "Erreurs GraphQL (la réponse HTTP reste 200)", ["code"])


class CountErrors(SchemaExtension):
    def on_operation(self):
        yield
        result = self.execution_context.result
        for error in getattr(result, "errors", None) or []:
            GRAPHQL_ERRORS.labels((error.extensions or {}).get("code", "INTERNAL")).inc()
