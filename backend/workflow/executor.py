from .weather import get_weather
from .llm_service import generate_itinerary
from .validator import validate_itinerary, validate_budget
from .planner import create_travel_plan


def execute_weather_task(destination):

    try:
        result = get_weather(destination)

        if not result.get("success"):
            return {
                "success": False,
                "error": result.get("error", "Weather unavailable")
            }

        return result

    except Exception as error:
        return {
            "success": False,
            "error": str(error)
        }


def execute_itinerary_task(travel_request, weather_data=None):

    try:
        result = generate_itinerary(
            travel_request,
            weather_data
        )

        if not result.get("success"):
            return {
                "success": False,
                "error": result.get("error", "AI generation failed")
            }

        return result

    except Exception as error:
        return {
            "success": False,
            "error": str(error)
        }


def execute_travel_workflow(travel_request):

    # Step 0: Plan workflow tasks
    plan = create_travel_plan(travel_request)

    # Step 1: Get weather information

    weather_result = execute_weather_task(
        travel_request["destination"]
    )

    weather_data = None
    warnings = []

    if weather_result["success"]:
        weather_data = weather_result["weather"]
    else:
        warnings.append("Weather service notice: Live weather forecast currently unavailable.")

    # Step 2: Generate itinerary using Gemini

    itinerary_result = execute_itinerary_task(
        travel_request,
        weather_data
    )

    if not itinerary_result["success"]:
        return {
            "success": False,
            "stage": "itinerary_generation",
            "error": itinerary_result["error"]
        }

    # Step 3: Validate itinerary

    itinerary = itinerary_result["itinerary"]

    validation = validate_itinerary(
        itinerary,
        travel_request["duration"]
    )

    if not validation["valid"]:
        return {
            "success": False,
            "stage": "validation",
            "errors": validation["errors"]
        }

    # Step 4: Validate budget if estimated cost is provided
    estimated_cost = itinerary.get("estimated_cost")
    budget_summary = None
    if isinstance(estimated_cost, (int, float)) and estimated_cost > 0:
        budget_summary = validate_budget(
            estimated_cost,
            travel_request["budget"]
        )
        if not budget_summary["valid"]:
            warnings.append(
                f"Budget notice: Estimated trip cost (₹{int(estimated_cost)}) exceeds your ₹{travel_request['budget']} budget by ₹{int(budget_summary['exceeded_amount'])}."
            )

    # Step 5: Return final result

    return {
        "success": True,
        "plan": plan.get("tasks", []),
        "itinerary": itinerary,
        "budget_summary": budget_summary,
        "weather": weather_data,
        "warnings": warnings
    }