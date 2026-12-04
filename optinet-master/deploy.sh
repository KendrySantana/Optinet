#!/bin/bash

# Directorio raiz del frontend
FRONTEND_PATH=/usr/share/sites/optinet

# Directorio publico del backend (web)
API_PATH=/usr/share/sites/apioptinet/web


sudo rm -rf "$FRONTEND_PATH/dist"
npm run build
sudo ln -s "$API_PATH" "$FRONTEND_PATH/dist/api"
sudo chown -R www-data: "$FRONTEND_PATH/dist"
