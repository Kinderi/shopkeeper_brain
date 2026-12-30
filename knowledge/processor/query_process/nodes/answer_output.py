from knowledge.processor.query_process.state import QueryGraphState
from knowledge.processor.query_process.base import BaseNode


class AnswerOutputNode(BaseNode):

    def process(self, state: QueryGraphState) -> QueryGraphState:
        pass