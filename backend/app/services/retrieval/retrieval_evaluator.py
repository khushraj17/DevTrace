
from app.schemas.evaluation import (
    RetrievalMetricResult,
    EvaluationSummary,
)


class RetrievalEvaluator:

    @staticmethod
    def calculate_metrics(
        retrieved_symbols: list[str],
        relevant_symbols: list[str],
        k: int,
    ) -> tuple[float, float, float]:

        if not relevant_symbols:
            raise ValueError("Ground-truth symbols cannot be empty.")

        if k < 1:
            raise ValueError("k must be positive.")

        # Evaluate unique logical symbols, preserving retrieval order.
        retrieved = list(dict.fromkeys(retrieved_symbols))[:k]
        relevant_set = set(relevant_symbols)

        relevant_retrieved = [
            symbol for symbol in retrieved
            if symbol in relevant_set
        ]

        # Standard Precision@K uses K as the denominator.
        precision = len(relevant_retrieved) / k

        recall = (
            len(set(relevant_retrieved)) / len(relevant_set)
        )

        reciprocal_rank = 0.0

        for rank, symbol in enumerate(retrieved, start=1):
            if symbol in relevant_set:
                reciprocal_rank = 1.0 / rank
                break

        return precision, recall, reciprocal_rank

    def evaluate(
        self,
        search_results: list[tuple[str, list[str], list[str]]],
        k: int = 5,
    ) -> EvaluationSummary:

        if not search_results:
            raise ValueError("No evaluation results provided.")

        results = []

        for question, retrieved_symbols, relevant_symbols in search_results:

            precision, recall, rr = self.calculate_metrics(
                retrieved_symbols=retrieved_symbols,
                relevant_symbols=relevant_symbols,
                k=k,
            )

            results.append(
                RetrievalMetricResult(
                    question=question,
                    precision_at_k=precision,
                    recall_at_k=recall,
                    reciprocal_rank=rr,
                    retrieved_symbols=list(
                        dict.fromkeys(retrieved_symbols)
                    )[:k],
                    relevant_symbols=relevant_symbols,
                )
            )

        count = len(results)

        return EvaluationSummary(
            k=k,
            total_questions=count,
            mean_precision_at_k=sum(
                r.precision_at_k for r in results
            ) / count,
            mean_recall_at_k=sum(
                r.recall_at_k for r in results
            ) / count,
            mean_reciprocal_rank=sum(
                r.reciprocal_rank for r in results
            ) / count,
            results=results,
        )
