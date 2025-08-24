# Let me also test the connection from Docker using the proper host name:
docker run --rm --network=host curlimages/curl:latest curl -s http://host.docker.internal:1234/v1/models | head -3

# Great! The connection from Docker to LM Studio works with host.docker.internal. Now let's rebuild the Docker image and test it:
cd /Volumes/Sonsunsy/Projects/_PERSONAL/ai-hedge-fund/docker && ./run.sh build

# Perfect! Now let's test the improved connection:
./run.sh --ticker AAPL --lm-studio main

# Skip docker
poetry run python src/main.py --tickers AAPL --lm-studio