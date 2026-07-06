"""SeismicFaultNet core — pure-Python compute layer (UI-agnostic, testable).

Nothing here imports Streamlit. Every module is unit-testable in isolation.
Pipeline: volume_io -> inference -> uncertainty/xai -> postprocess -> report_llm.
"""
