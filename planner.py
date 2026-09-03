"""
Research Planner for Agentic RAG Researcher v2.0

Handles query decomposition and research planning.
"""

import re
from typing import List, Optional
from dataclasses import dataclass
import uuid

from langchain_core.prompts import ChatPromptTemplate
from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, HumanMessage

from config import config
from state import ResearchPlan, SubQuestion


class QueryComplexity:
    """Query complexity classification."""
    SIMPLE = "simple"    # Direct factual question
    MODERATE = "moderate" # Multi-faceted, may need 2-3 sources
    COMPLEX = "complex"   # Multi-part, requires synthesis and analysis


@dataclass
class PlanningResult:
    """Result of query planning."""
    plan: ResearchPlan
    complexity: str
    reasoning: str


class Planner:
    """Plans research strategies for user queries."""

    def __init__(self, model_config=None):
        self.model_config = model_config or config.model
        self.llm = self._initialize_llm()
        self.planning_prompt = self._create_planning_prompt()
        self.complexity_prompt = self._create_complexity_prompt()

    def _initialize_llm(self):
        """Initialize the LLM for planning."""
        try:
            return ChatGroq(
                model_name=self.model_config.model_name,
                temperature=0.1,  # Low temperature for consistent planning
                max_tokens=1000,
                groq_api_key=self.model_config.api_key,
            )
        except Exception as e:
            print(f"[Planner] LLM initialization warning: {e}")
            return None

    def _create_planning_prompt(self) -> ChatPromptTemplate:
        """Create the planning prompt template."""
        system_prompt = """You are an expert research planner. Given a user's research query, your task is to:

1. Determine if the query needs decomposition into sub-questions
2. If decomposition is needed, break it down into logical sub-questions
3. Identify any dependencies between sub-questions
4. Create a bounded research plan that will thoroughly answer the original query

Consider:
- Simple factual questions (e.g., "What is the capital of France?") do NOT need decomposition
- Multi-part questions (e.g., "What is X and how does it relate to Y?") MAY need decomposition
- Complex analytical questions (e.g., "Analyze the impact of A on B and propose solutions") OFTEN need decomposition

For each sub-question, ensure it is:
- Focused and answerable
- Not overlapping with other sub-questions unnecessarily
- Actionable with available tools (web search, Wikipedia, memory)

Output format:
- requires_decomposition: true or false
- complexity: simple, moderate, or complex
- subquestions: list of sub-questions
- reasoning: brief explanation

If no decomposition is needed, subquestions should be an empty list."""

        return ChatPromptTemplate.from_messages([
            ("system", system_prompt),
            ("human", "Research Query: {query}")
        ])

    def _create_complexity_prompt(self) -> ChatPromptTemplate:
        """Create the complexity assessment prompt."""
        return ChatPromptTemplate.from_messages([
            ("system", """Classify the research query complexity:
- SIMPLE: Direct factual question answerable with 1-2 sources
- MODERATE: Requires gathering information from multiple sources or perspectives
- COMPLEX: Requires synthesis, analysis, or multi-step reasoning

Query: {query}

Respond with only: SIMPLE, MODERATE, or COMPLEX"""),
            ("human", "")
        ])

    def plan_research(self, query: str) -> PlanningResult:
        """
        Create a research plan for the given query.

        Args:
            query: The user's research query

        Returns:
            PlanningResult containing the plan and metadata
        """
        if not self.llm:
            # Fallback to rule-based planning
            return self._fallback_plan(query)

        try:
            # Assess complexity
            complexity = self._assess_complexity(query)

            # Generate plan if decomposition likely needed
            if complexity in ["moderate", "complex"]:
                plan = self._generate_decomposition_plan(query)
            else:
                plan = ResearchPlan(
                    subquestions=[],
                    requires_decomposition=False,
                    original_complexity=complexity,
                )

            reasoning = f"Query classified as {complexity}. " + \
                       ("Decomposition recommended." if plan.requires_decomposition else "No decomposition needed.")

            return PlanningResult(
                plan=plan,
                complexity=complexity,
                reasoning=reasoning
            )

        except Exception as e:
            print(f"[Planner] Planning error: {e}")
            return self._fallback_plan(query)

    def _assess_complexity(self, query: str) -> str:
        """Assess query complexity using LLM or heuristics."""
        # Heuristic fallback
        question_indicators = len(re.findall(r'\b(what|how|why|when|where|who)\b', query.lower()))
        and_count = query.lower().count(' and ')
        or_count = query.lower().count(' or ')
        comma_count = query.count(',')

        complexity_score = question_indicators + and_count + or_count + (comma_count * 0.5)

        if complexity_score <= 1:
            return "simple"
        elif complexity_score <= 3:
            return "moderate"
        else:
            return "complex"

    def _generate_decomposition_plan(self, query: str) -> ResearchPlan:
        """Generate a decomposition plan using LLM."""
        try:
            prompt_text = self.planning_prompt.format(query=query)
            response = self.llm.invoke([SystemMessage(content=prompt_text.split("\n\n")[0]),
                                      HumanMessage(content=query)])

            # Parse JSON response
            import json
            # Extract JSON from response
            json_match = re.search(r'\{[\s\S]*\}', response.content)
            if json_match:
                plan_data = json.loads(json_match.group())

                subquestions = []
                for i, sq_data in enumerate(plan_data.get("subquestions", [])):
                    subquestion = SubQuestion(
                        subquestion_id=str(uuid.uuid4())[:8],
                        question=sq_data.get("question", ""),
                        dependencies=sq_data.get("dependencies", []),
                    )
                    subquestions.append(subquestion)

                return ResearchPlan(
                    subquestions=subquestions,
                    requires_decomposition=plan_data.get("requires_decomposition", False),
                    original_complexity=plan_data.get("complexity", "moderate"),
                )
            else:
                # Fallback if JSON parsing fails
                return self._heuristic_decomposition(query)

        except Exception as e:
            print(f"[Planner] LLM planning failed: {e}, using heuristic")
            return self._heuristic_decomposition(query)

    def _heuristic_decomposition(self, query: str) -> ResearchPlan:
        """Fallback heuristic-based decomposition."""
        subquestions = []

        # Simple patterns for decomposition
        if " and " in query.lower():
            parts = re.split(r'\s+and\s+', query, flags=re.IGNORECASE)
            if len(parts) > 1:
                for i, part in enumerate(parts):
                    if len(part.strip()) > 10:  # Avoid tiny fragments
                        subquestions.append(SubQuestion(
                            subquestion_id=str(uuid.uuid4())[:8],
                            question=part.strip(),
                            dependencies=[] if i == 0 else [subquestions[i-1].subquestion_id]
                        ))

        # If no clear decomposition, treat as single question
        if not subquestions:
            subquestions = [SubQuestion(
                subquestion_id=str(uuid.uuid4())[:8],
                question=query,
                dependencies=[]
            )]

        return ResearchPlan(
            subquestions=subquestions,
            requires_decomposition=len(subquestions) > 1,
            original_complexity="moderate" if len(subquestions) > 1 else "simple",
        )

    def _fallback_plan(self, query: str) -> PlanningResult:
        """Completely fallback planning when LLM unavailable."""
        plan = self._heuristic_decomposition(query)
        complexity = plan.original_complexity

        return PlanningResult(
            plan=plan,
            complexity=complexity,
            reasoning=f"Heuristic planning: classified as {complexity}"
        )


# Global planner instance
_planner_instance: Optional[Planner] = None


def get_planner() -> Planner:
    """Get the global planner instance."""
    global _planner_instance
    if _planner_instance is None:
        _planner_instance = Planner()
    return _planner_instance