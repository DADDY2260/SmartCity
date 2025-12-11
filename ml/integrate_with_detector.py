"""
Integration Script: Update live_ai_detector.py to use ML enhancements
=====================================================================

This script shows how to integrate ML modules with live_ai_detector.py
"""

# Example integration code for live_ai_detector.py

"""
To integrate ML enhancements into live_ai_detector.py, add this at the top:

from ml.integration_live_system import LiveSystemMLIntegration

Then in LiveAIProblemDetector.__init__:
    # Initialize ML integration
    ml_config = {
        "models_dir": "models/trained",
        "data_dir": "data/historical"
    }
    self.ml_integration = LiveSystemMLIntegration(ml_config)

In analyze_live_complaints method, enhance each complaint:
    enhanced_complaints = []
    for complaint in complaints:
        enhanced = await self.ml_integration.enhance_problem_detection(complaint)
        enhanced_complaints.append(enhanced)
    
    # Use enhanced complaints for analysis
    # ... rest of analysis code

In detect_problems method, use ML severity prediction:
    for problem in detected_problems:
        ml_severity = await self.ml_integration.predict_severity_ml(problem)
        problem['severity'] = ml_severity.get('severity', problem.get('severity', 'medium'))
        problem['ml_confidence'] = ml_severity.get('confidence', 0.75)
"""

# This is a reference file showing integration points
# The actual integration should be done by modifying live_ai_detector.py directly

