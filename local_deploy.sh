#!/bin/bash
set -e

poetry ivcap docker-build
poetry ivcap docker-run -- --port 8080
