from input_guard import input_guard
from output_guard import output_guard

def run_pipeline(user_input):
    if not input_guard(user_input):
        return "Input blocked"
    
    # Model processing here
    response = "Sample response"
    
    if not output_guard(response):
        return "Output blocked"
    
    return response

if __name__ == "__main__":
    print(run_pipeline("Hello"))
