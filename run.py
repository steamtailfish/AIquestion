"""Run the AI questionnaire web application from the project root."""

from questionnaire_app import create_application


application = create_application()


if __name__ == "__main__":
    application.run(
        host=application.config["HOST"],
        port=application.config["PORT"],
        debug=application.config["DEBUG"],
    )
