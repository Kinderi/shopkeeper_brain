from knowledge.processor.query_process.base import BaseNode
from knowledge.processor.query_process.state import QueryGraphState


class RrfNode(BaseNode):

    def process(self, state: QueryGraphState) -> QueryGraphState:
        pass