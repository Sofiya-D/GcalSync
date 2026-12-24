#!/bin/bash

# install dependencies

echo "Installing python pip..."
sudo apt install -y python3-pip
echo "Installing python venv..."
sudo apt install -y python3.12-venv
echo "Initing python venv..."
python3 -m venv .venv
echo "Activating pyhton venv..."
source .venv/bin/activate
echo "Updating pip..."
pip install --upgrade pip

echo "Installing keyring..."
pip install keyring
echo "Installing keyrings.alt..."
pip install keyrings.alt
echo "Installing google_auth_oauthlib..."
pip install google_auth_oauthlib
echo "Installing google-api-python-client..."
pip install google-api-python-client

echo "Installing icalendar..."
pip install icalendar
echo "Installing pyyaml..."
pip install pyyaml
echo "Installing pydantic..."
pip install pydantic
