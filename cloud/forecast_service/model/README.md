Put `ar_model.json` here to make the service use the trained AR model.
Without it the service uses the linear-trend model.

Generate it from measured data with:

    python -m aqm_forecast.export <table>_1min.csv --json cloud/forecast_service/model/ar_model.json
