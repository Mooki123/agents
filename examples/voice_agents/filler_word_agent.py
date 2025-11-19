"""
Filler Word Interruption Handling Agent

This example demonstrates how to use the FillerWordFilter to intelligently handle
filler words and sounds during real-time conversations.

The agent will:
- Ignore filler words (uh, umm, hmm, etc.) when the agent is speaking
- Register those same words as valid speech when the agent is quiet
- Immediately stop on genuine user interruptions (wait, stop, no, etc.)
"""

import logging

from dotenv import load_dotenv

from livekit.agents import (
    Agent,
    AgentServer,
    AgentSession,
    JobContext,
    JobProcess,
    MetricsCollectedEvent,
    RunContext,
    cli,
    metrics,
    room_io,
)
from livekit.agents.llm import function_tool
from livekit.agents.voice import create_default_filter
from livekit.plugins import silero
from livekit.plugins.turn_detector.multilingual import MultilingualModel

logger = logging.getLogger("filler-word-agent")

load_dotenv()


class FillerAwareAgent(Agent):
    def __init__(self) -> None:
        super().__init__(
            instructions="You are Kelly, a friendly voice assistant built by LiveKit. "
            "Keep your responses concise and conversational. "
            "Do not use emojis, asterisks, markdown, or special characters. "
            "You are curious, friendly, and have a sense of humor. "
            "Sometimes users might say 'uh', 'umm', or 'hmm' while you're speaking - "
            "that's normal, just continue your response naturally.",
        )

    async def on_enter(self):
        # Generate initial greeting
        self.session.generate_reply(
            instructions="Greet the user warmly and explain that you're a demo "
            "showing filler word handling. Tell them they can interrupt you "
            "anytime, but casual filler sounds won't disrupt your speech."
        )

    @function_tool
    async def get_current_time(self, context: RunContext):
        """Get the current time.
        
        Args:
            context: The runtime context
        """
        import datetime
        
        now = datetime.datetime.now()
        return f"The current time is {now.strftime('%I:%M %p')}."

    @function_tool
    async def lookup_weather(
        self, context: RunContext, location: str, latitude: str, longitude: str
    ):
        """Get weather information for a location.
        
        Args:
            location: The city or region to look up
            latitude: The latitude (you should estimate this)
            longitude: The longitude (you should estimate this)
        """
        logger.info(f"Looking up weather for {location}")
        return f"The weather in {location} is sunny with a temperature of 72 degrees."


server = AgentServer()


def prewarm(proc: JobProcess):
    """Prewarm resources that can be reused across sessions."""
    proc.userdata["vad"] = silero.VAD.load()
    
    # Create a filler word filter with default English fillers
    # You can customize this with additional filler words or different languages
    proc.userdata["filler_filter"] = create_default_filter(
        language="english",
        additional_fillers=["yeah", "okay"],  # Add custom fillers
        min_confidence_threshold=0.5,  # Only filter high-confidence transcripts
        max_non_filler_words=0,  # Pure fillers only
    )


server.setup_fnc = prewarm


@server.rtc_session()
async def entrypoint(ctx: JobContext):
    """
    Main entrypoint for the agent session.
    
    This demonstrates how to configure filler word filtering to prevent
    false interruptions during agent speech.
    """
    # Add context fields for logging
    ctx.log_context_fields = {
        "room": ctx.room.name,
    }
    
    # Create the agent session with filler word filtering enabled
    session = AgentSession(
        # Speech-to-text for transcribing user input
        stt="deepgram/nova-3",
        
        # LLM for processing and generating responses
        llm="openai/gpt-4.1-mini",
        
        # Text-to-speech for agent voice
        tts="cartesia/sonic-2:9626c31c-bec5-4cca-baa8-f8ba9e84c8bc",
        
        # Turn detection to know when user has finished speaking
        turn_detection=MultilingualModel(),
        vad=ctx.proc.userdata["vad"],
        
        # Enable preemptive generation for lower latency
        preemptive_generation=True,
        
        # False interruption handling
        resume_false_interruption=True,
        false_interruption_timeout=1.0,
        
        # ⭐ FILLER WORD FILTER - This is the key feature! ⭐
        # When enabled, filler words like "uh", "umm", "hmm" will be ignored
        # during agent speech, preventing false interruptions.
        filler_word_filter=ctx.proc.userdata["filler_filter"],
    )
    
    # Log metrics for debugging and monitoring
    usage_collector = metrics.UsageCollector()

    @session.on("metrics_collected")
    def _on_metrics_collected(ev: MetricsCollectedEvent):
        metrics.log_metrics(ev.metrics)
        usage_collector.collect(ev.metrics)

    async def log_usage():
        summary = usage_collector.get_summary()
        logger.info(f"Session Usage Summary: {summary}")

    ctx.add_shutdown_callback(log_usage)
    
    # Start the agent session
    await session.start(
        agent=FillerAwareAgent(),
        room=ctx.room,
        room_options=room_io.RoomOptions(
            audio_input=room_io.AudioInputOptions(
                # Uncomment to enable noise cancellation
                # noise_cancellation=noise_cancellation.BVC(),
            ),
        ),
    )
    
    logger.info("Filler word agent session started successfully!")


if __name__ == "__main__":
    cli.run_app(server)

