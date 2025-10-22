# Configuration Examples

This directory contains example configuration files for the appointment scheduling system.

## Files

- `example-services.json`: Sample service definitions
- `example-hours.json`: Sample business hours
- `example-routing.json`: Sample routing configuration

## Usage

These are templates. After deployment, actual configuration is stored in DynamoDB.

To update configuration:

```bash
# Edit the JSON file with your settings
vim example-services.json

# Upload to DynamoDB
python tools/import_config.py --file config/example-services.json
```

## Customization

See [docs/CONFIG_GUIDE.md](../docs/CONFIG_GUIDE.md) for detailed configuration options.


