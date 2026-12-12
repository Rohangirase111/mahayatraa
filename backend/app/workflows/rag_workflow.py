
"""LangGraph workflow for MahaYatra AI Travel Assistant."""

import re
from typing import Any, TypedDict
from langgraph.graph import END, START, StateGraph

from app.services.langchain_service import run_grounded_qa_chain
from app.services.rag_service import knowledge_service
from app.services.weather_service import (
    get_weather,
    format_weather_response,
)


class RAGWorkflowState(TypedDict, total=False):
    question: str
    top_k: int
    category_filter: str | None
    destination_id_filter: str | None
    retrieval_mode: str
    retrieved_chunks: list[dict[str, Any]]
    answer: str
    llm_used: bool
    model: str | None
    fallback_reason: str | None
    workflow_steps: list[str]
    intent: str


# 1. Analyze and classify user query

def _analyze_query_node(
    state: RAGWorkflowState
) -> RAGWorkflowState:

    question = state["question"].strip()

    normalized = re.sub(
        r"[^\w\s]", "", question.lower()
    )

    normalized = " ".join(normalized.split())

    greetings = {
        "hi", "hello", "hey", "hii", "hiii",
        "heyy", "hello there", "hey bro",
        "good morning", "good afternoon",
        "good evening", "namaste", "namaskar"
    }

    conversations = {
        "how are you", "how are you doing",
        "how r u", "whats up", "how is it going"
    }

    thanks = {
        "thanks", "thank you", "thank you so much",
        "thanks bro", "thank you bro"
    }

    introductions = {
        "who are you", "what are you",
        "what is your name", "introduce yourself"
    }

    capabilities = {
        "what can you do", "how can you help me",
        "help", "what can you help me with"
    }

    if normalized in greetings:
        intent = "greeting"

    elif normalized in conversations:
        intent = "conversation"

    elif normalized in thanks:
        intent = "thanks"

    elif normalized in introductions:
        intent = "introduction"

    elif normalized in capabilities:
        intent = "capabilities"

    elif (
        re.search(
            r"\b(weather|temperature|rain|rainfall|forecast|humidity)\b",
            normalized
        )
        and not re.search(
            r"\b(season|best time|itinerary|plan|budget|hotels|trip)\b",
            normalized
        )
    ):
        intent = "weather"

    else:
        intent = "tourism"

    steps = list(state.get("workflow_steps", []))
    steps.append("analyze_query")
    steps.append("classify_intent")

    return {
        "question": question,
        "intent": intent,
        "workflow_steps": steps,
    }


# 2. Route query according to intent

def _route_after_analysis(
    state: RAGWorkflowState
) -> str:

    if state.get("intent") in {
        "greeting",
        "conversation",
        "thanks",
        "introduction",
        "capabilities"
    }:
        return "conversational_response"

    if state.get("intent") == "weather":
        return "weather_response"

    return "retrieve_chunks"


# 3. Handle greetings and basic conversations

def _conversational_response_node(
    state: RAGWorkflowState
) -> RAGWorkflowState:

    intent = state.get("intent")

    responses = {
        "greeting": (
            "Hello! Welcome to MahaYatra! "
            "I am your AI-powered Maharashtra travel assistant. "
            "Where would you like to travel today?"
        ),

        "conversation": (
            "I'm doing great! Thanks for asking. "
            "I'm ready to help you explore Maharashtra "
            "and plan your next adventure."
        ),

        "thanks": (
            "You're welcome! Happy to help. "
            "Let me know if you need any more travel assistance."
        ),

        "introduction": (
            "I am MahaYatra AI, your intelligent Maharashtra "
            "travel assistant powered by Google Gemini, "
            "LangChain, LangGraph and RAG. "
            "I can help you explore destinations and plan trips."
        ),

        "capabilities": (
            "I can help you with:\n\n"
            "- Maharashtra destination discovery\n"
            "- Personalized travel itineraries\n"
            "- Trip budget estimation\n"
            "- Transportation suggestions\n"
            "- Hotel and accommodation suggestions\n"
            "- Local food recommendations\n"
            "- Current weather and 3-day forecasts\n"
            "- Best time to visit destinations\n\n"
            "Tell me your starting location, budget "
            "and travel duration to get started!"
        ),
    }

    steps = list(state.get("workflow_steps", []))
    steps.append("conversational_response")

    return {
        "answer": responses.get(
            intent,
            "Hello! How can I help you plan your trip?"
        ),
        "retrieval_mode": "direct_response",
        "retrieved_chunks": [],
        "llm_used": False,
        "model": None,
        "fallback_reason": None,
        "workflow_steps": steps,
    }


# 4. Handle live weather queries

def _weather_response_node(
    state: RAGWorkflowState
) -> RAGWorkflowState:

    question = state["question"].strip()

    steps = list(state.get("workflow_steps", []))
    steps.append("weather_response")

    # Extract location from the question

    match = re.search(
        r"\b(?:in|at|for|near|of)\s+(.+)",
        question,
        re.IGNORECASE
    )

    city = match.group(1) if match else ""

    # Support queries such as "Pune weather"

    if not city:
        match = re.match(
            r"^(.+?)\s+(?:weather|temperature|forecast)\b",
            question,
            re.IGNORECASE
        )

        if match:
            city = match.group(1)

    # Remove unnecessary words

    city = re.sub(
        r"\b(right now|this weekend|today|tomorrow|"
        r"now|currently|please|tonight)\b",
        "",
        city,
        flags=re.IGNORECASE
    )

    city = " ".join(city.split())
    city = city.strip(" ?,!.")

    if city.lower() in {
        "", "what is", "what's", "current",
        "current weather", "the", "what is the",
        "me", "here", "what is todays",
        "what is today's", "today's",
        "todays", "tell me the"
    }:
        city = ""

    # Ask for location if it is missing

    if not city:

        answer = (
            "Sure! I can provide current weather "
            "and a 3-day forecast.\n\n"
            "Please include your city or destination "
            "in the weather question.\n\n"
            "For example:\n"
            "- Weather in Pune\n"
            "- Temperature in Nashik\n"
            "- Will it rain tomorrow in Lonavala?"
        )

        mode = "weather_clarification"
        fallback_reason = None

    else:

        try:
            weather = get_weather(city)
            answer = format_weather_response(weather)

            mode = (
                "live_weather"
                if weather.get("ok")
                else "weather_unavailable"
            )

            fallback_reason = (
                None
                if weather.get("ok")
                else weather.get("error")
            )

        except (KeyError, IndexError, TypeError, ValueError):
            answer = (
                "Live weather information is currently "
                "unavailable. Please try again later."
            )

            mode = "weather_unavailable"
            fallback_reason = "invalid_weather_response"

        steps.append("open_meteo_api")

    return {
        "answer": answer,
        "retrieval_mode": mode,
        "retrieved_chunks": [],
        "llm_used": False,
        "model": None,
        "fallback_reason": fallback_reason,
        "workflow_steps": steps,
    }


# 5. Retrieve relevant knowledge using existing RAG

def _retrieve_chunks_node(
    state: RAGWorkflowState
) -> RAGWorkflowState:

    res = knowledge_service.query_chunks(
        query_text=state["question"],
        top_k=state.get("top_k", 4),
        category=state.get("category_filter"),
        destination_id=state.get("destination_id_filter"),
    )

    steps = list(state.get("workflow_steps", []))
    steps.append("retrieve_chunks")

    return {
        "retrieval_mode": res.get("mode", "unknown"),
        "retrieved_chunks": res.get("results", []),
        "workflow_steps": steps,
    }


# 6. Check whether relevant knowledge was found

def _route_after_retrieval(
    state: RAGWorkflowState
) -> str:

    if state.get("retrieved_chunks"):
        return "generate_grounded_answer"

    return "no_context_fallback"


# 7. Generate grounded RAG + Gemini response

def _generate_grounded_answer_node(
    state: RAGWorkflowState
) -> RAGWorkflowState:

    qa_result = run_grounded_qa_chain(
        question=state["question"],
        chunks=state.get("retrieved_chunks", []),
    )

    steps = list(state.get("workflow_steps", []))
    steps.append("generate_grounded_answer")

    return {
        "answer": qa_result["answer"],
        "llm_used": qa_result["llm_used"],
        "model": qa_result["model"],
        "fallback_reason": qa_result["fallback_reason"],
        "workflow_steps": steps,
    }


# 8. Gemini fallback when RAG knowledge is missing

def _no_context_fallback_node(
    state: RAGWorkflowState
) -> RAGWorkflowState:

    qa_result = run_grounded_qa_chain(
        question=state["question"],
        chunks=[],
    )

    steps = list(state.get("workflow_steps", []))
    steps.append("no_context_fallback")
    steps.append("gemini_general_fallback")

    answer = qa_result["answer"]

    if qa_result["llm_used"]:
        answer += (
            "\n\n---\n\n"
            "*Note: No matching MahaYatra knowledge-base "
            "records were found for this query. "
            "Any additional travel information is not "
            "verified by the MahaYatra knowledge base.*"
        )

    return {
        "answer": answer,
        "retrieval_mode": state.get(
            "retrieval_mode", "unknown"
        ),
        "retrieved_chunks": [],
        "llm_used": qa_result["llm_used"],
        "model": qa_result["model"],
        "fallback_reason": qa_result["fallback_reason"],
        "workflow_steps": steps,
    }


# 9. Build the complete LangGraph workflow

def build_rag_workflow():

    graph = StateGraph(RAGWorkflowState)

    # Register all nodes

    graph.add_node(
        "analyze_query",
        _analyze_query_node
    )

    graph.add_node(
        "conversational_response",
        _conversational_response_node
    )

    graph.add_node(
        "weather_response",
        _weather_response_node
    )

    graph.add_node(
        "retrieve_chunks",
        _retrieve_chunks_node
    )

    graph.add_node(
        "generate_grounded_answer",
        _generate_grounded_answer_node
    )

    graph.add_node(
        "no_context_fallback",
        _no_context_fallback_node
    )

    # Start workflow

    graph.add_edge(
        START,
        "analyze_query"
    )

    # Route according to query intent

    graph.add_conditional_edges(
        "analyze_query",
        _route_after_analysis,
        {
            "conversational_response": "conversational_response",
            "weather_response": "weather_response",
            "retrieve_chunks": "retrieve_chunks",
        },
    )

    # Route according to knowledge availability

    graph.add_conditional_edges(
        "retrieve_chunks",
        _route_after_retrieval,
        {
            "generate_grounded_answer": "generate_grounded_answer",
            "no_context_fallback": "no_context_fallback",
        },
    )

    # End workflow after generating response

    graph.add_edge(
        "conversational_response",
        END
    )

    graph.add_edge(
        "weather_response",
        END
    )

    graph.add_edge(
        "generate_grounded_answer",
        END
    )

    graph.add_edge(
        "no_context_fallback",
        END
    )

    return graph.compile()


rag_workflow = build_rag_workflow()
