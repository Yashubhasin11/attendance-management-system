{
    #Use IntelliSense to learn about possible attributes.
    #Hover to view descriptions of existing attributes.
    #For more information, visit: https://go.microsoft.com/fwlink/?linkid=830387
    "version": "0.2.0",
    "configurations": [
        {
            "name": "Python: Run app.py (Flask)",
            "type": "python",
            "request": "launch",
            "program": "${workspaceFolder}/app.py",
            "console": "integratedTerminal",
            "justMyCode": True,
            "env": {
                "FLASK_ENV": "development"
            }
        },
        {
            "type": "chrome",
            "request": "launch",
            "name": "Open site (http://localhost:5000)",
            "url": "http://localhost:5000",
            "webRoot": "${workspaceFolder}"
        }
    ]
}