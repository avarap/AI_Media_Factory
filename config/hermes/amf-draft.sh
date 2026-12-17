#!/bin/bash
set -eu
umask 077
cd /opt/data/amf/repo
exec /opt/hermes/.venv/bin/python -m factory.hermes_poll
