"""CrewAI: ভূমিকা (role) দিয়ে ভাগ করা দল।"""
import os
from crewai import LLM, Agent, Crew, Process, Task

fast = LLM(model="openai/deepseek-flash", base_url=os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com"),
           api_key=os.environ["DEEPSEEK_API_KEY"])
researcher = Agent(role="গবেষক", goal="{topic} সম্পর্কে যাচাইযোগ্য তথ্য আনা", llm=fast, max_iter=5,
                   backstory="তুমি উৎস ছাড়া কিছু বলো না।")
writer = Agent(role="লেখক", goal="সহজ বাংলায় লেখা", llm=fast, max_iter=5,
               backstory="তুমি ১০ বছরের শিশুকেও বোঝাতে পারো।")
research = Task(description="{topic} নিয়ে ৩টি তথ্য বের করো।", expected_output="৩টি bullet", agent=researcher)
write = Task(description="তথ্যগুলো দিয়ে ১০০ শব্দের লেখা দাও।", expected_output="একটি অনুচ্ছেদ",
             agent=writer, context=[research])
crew = Crew(agents=[researcher, writer], tasks=[research, write], process=Process.sequential, max_rpm=30)
result = crew.kickoff(inputs={"topic": "ভেষজ চা"})
print(result.raw[:200])
print(result.token_usage)
