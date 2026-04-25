from EduPulse import EduPulse_agent, logger
from langchain_core.messages import HumanMessage

def main():
    print("\n" + "="*50)
    print("EduPulse: Autonomous Dean of Studies [cite: 4]")
    print("="*50 + "\n")

    user_query = input("What do you want to learn today? (For example: Python for Beginners): ")
    initial_input = {
        "messages": [HumanMessage(content=user_query)],
        "roadmap_data": "",
        "resources_data": ""
    }

    print(f"\n Starting educational journey for: {user_query}...\n")

    try:
        for update in EduPulse_agent.stream(initial_input, stream_mode="updates"):
            for node_name, output in update.items():
                print(f" Agent completed: [{node_name}] its task.")
                
                if 'roadmap_data' in output and output['roadmap_data']:
                    print(" The road map has been updated.")
                
                if 'resources_data' in output and output['resources_data']:
                    print("Found educational resources.")

        print("\n" + "="*50)
        print("Process completed successfully!")
        print("Check the 'roadmap.json' and 'quiz.json' files to view the results.")
        print("="*50)

    except Exception as e:
        print(f"Unexpected error occurred: {e}")
        logger.error(f"Main Execution Error: {e}")

if __name__ == "__main__":
    main()