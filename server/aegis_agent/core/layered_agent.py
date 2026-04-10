from typing import Optional
from .agent import Agent
from .task_complexity_estimator import create_default_estimator
from .processing_path_selector import create_default_selector, ProcessingPath

class LayeredAgent(Agent):
    def __init__(
        self,
        llm=None,
        tools=None,
        system_prompt=None,
        name="LayeredAgent",
        version="1.0.0",
        description="Intelligent layered agent with complexity-based routing",
        max_iterations=10,
        created_at=None,
        instance_id=None,
        complexity_estimator=None,
        path_selector=None
    ):
        super().__init__(
            llm=llm,
            tools=tools,
            system_prompt=system_prompt,
            name=name,
            version=version,
            description=description,
            max_iterations=max_iterations,
            created_at=created_at,
            instance_id=instance_id
        )
        
        self.complexity_estimator = complexity_estimator or create_default_estimator()
        self.path_selector = path_selector or create_default_selector()
    
    def run(
        self,
        user_input: str,
        verbose: bool = True,
        debug: bool = False,
        output_dir: Optional[str] = None,
        enable_self_healing: bool = True,
        enable_sandbox: bool = True
    ) -> str:
        complexity_level = self.complexity_estimator.estimate(user_input)
        path = self.path_selector._map_complexity_to_path(complexity_level)
        
        if verbose:
            print(f"Task complexity: {complexity_level.value}")
            print(f"Selected path: {path.value}")
        
        if path == ProcessingPath.SIMPLE:
            return super().run(user_input, verbose, debug, output_dir, enable_self_healing=False, enable_sandbox=False)
        else:
            return super().run(user_input, verbose, debug, output_dir, enable_self_healing=enable_self_healing, enable_sandbox=enable_sandbox)

def create_layered_agent(**kwargs) -> LayeredAgent:
    return LayeredAgent(**kwargs)