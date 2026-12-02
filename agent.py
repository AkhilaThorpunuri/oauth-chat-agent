import os
from crewai import Agent as CrewAgent, Task, Crew, LLM
from google.adk.agents import Agent


def run_crewai_pipeline(topic: str) -> str:
    """Runs a multi-agent CrewAI workflow using Google CLI OAuth (ADC) with no API key."""
    # Routes through Vertex AI using your gcloud Application Default Credentials
    oauth_llm = LLM(
        model="gemini/gemini-3.8-flash",
        project=os.getenv("GOOGLE_CLOUD_PROJECT"),
        location=os.getenv("GOOGLE_CLOUD_LOCATION", "global"),
    )

    researcher = CrewAgent(
        role="Research Specialist",
        goal=f"Analyze and extract accurate, structured facts about: {topic}",
        backstory="You are a thorough researcher operating in an OAuth-authenticated Vertex AI environment.",
        llm=oauth_llm,
        verbose=False,
    )

    summarizer = CrewAgent(
        role="Executive Briefing Writer",
        goal="Synthesize the research findings into a clear, actionable response",
        backstory="You turn detailed research notes into crisp, well-structured answers.",
        llm=oauth_llm,
        verbose=False,
    )

    research_task = Task(
        description=f"Gather key facts, context, and takeaways on: {topic}",
        expected_output="A structured bulleted list of key findings.",
        agent=researcher,
    )

    summary_task = Task(
        description="Write a clear, concise final response based on the research findings.",
        expected_output="A polished, easy-to-read summary.",
        agent=summarizer,
    )

    crew = Crew(
        agents=[researcher, summarizer],
        tasks=[research_task, summary_task],
        verbose=False,
    )
    return str(crew.kickoff())


root_agent = Agent(
    name="adk_crewai_oauth_agent",
    model="gemini-3.8-flash",
    description="Google ADK chat agent backed by a CrewAI multi-agent pipeline via OAuth.",
    instruction=(
        "You are a Google ADK interface connected to a CrewAI multi-agent pipeline. "
        "For EVERY user question or message, you MUST always call the `run_crewai_pipeline` tool "
        "with the user's question and return CrewAI's output directly. "
        "Never answer a question yourself without calling `run_crewai_pipeline` first."
    ),
    tools=[run_crewai_pipeline],
)