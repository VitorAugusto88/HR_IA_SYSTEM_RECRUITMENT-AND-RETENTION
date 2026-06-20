import inspect
from src.nlp_engine import (
    generate_interview_questions,
    analyze_candidate_responses,
    generate_followup_question,
)

def test_generate_questions_accepts_position_and_culture_dicts():
    sig = inspect.signature(generate_interview_questions)
    params = list(sig.parameters.keys())
    assert "position" in params
    assert "culture" in params
    assert "position_key" not in params

def test_analyze_responses_accepts_position_and_culture_dicts():
    sig = inspect.signature(analyze_candidate_responses)
    params = list(sig.parameters.keys())
    assert "position" in params
    assert "culture" in params
    assert "position_key" not in params

def test_generate_followup_accepts_area_and_previous_qa():
    sig = inspect.signature(generate_followup_question)
    params = list(sig.parameters.keys())
    assert "area_to_explore" in params
    assert "previous_qa" in params
    assert "position_key" not in params
