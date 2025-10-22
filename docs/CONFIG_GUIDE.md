# Configuration Guide

## Overview

This guide explains how to configure services, hours, routing, and other business settings for the AI Phone Scheduling Agent.

## Configuration Storage

All configuration is stored in DynamoDB `ConfigTable`:

- **Primary Key (pk)**: `BUS#<businessId>`
- **Sort Key (sk)**: `TYPE#<configType>`
- **Config Types**: `services`, `hours`, `routing`

## Services Configuration

Define available appointment services, durations, and staff assignments.

### Service Schema

```json
{
  "pk": "BUS#default",
  "sk": "TYPE#services",
  "name": "My Business",
  "timezone": "America/New_York",
  "services": [
    {
      "service_id": "consultation",
      "name": "Initial Consultation",
      "duration_minutes": 30,
      "buffer_minutes": 10,
      "description": "30-minute consultation with our team",
      "active": true,
      "staff_ids": ["staff-1", "staff-2"],
      "price": 50.00
    }
  ],
  "routing": {
    "default_staff": "staff-1",
    "allow_staff_preference": true
  },
  "updated_at": "2024-10-20T12:00:00Z"
}
```

### Service Fields

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| service_id | string | Yes | Unique identifier (lowercase, no spaces) |
| name | string | Yes | Display name |
| duration_minutes | number | Yes | Service duration |
| buffer_minutes | number | No | Buffer time after appointment (default: 0) |
| description | string | No | Service description |
| active | boolean | Yes | Whether service is bookable |
| staff_ids | array | No | Staff members who can provide this service |
| price | number | No | Service price (informational) |

### Example Services

```json
{
  "services": [
    {
      "service_id": "consultation",
      "name": "Initial Consultation",
      "duration_minutes": 30,
      "buffer_minutes": 10,
      "active": true,
      "staff_ids": ["staff-1", "staff-2"],
      "price": 75.00
    },
    {
      "service_id": "standard",
      "name": "Standard Service",
      "duration_minutes": 60,
      "buffer_minutes": 15,
      "active": true,
      "staff_ids": ["staff-1", "staff-2", "staff-3"],
      "price": 150.00
    },
    {
      "service_id": "extended",
      "name": "Extended Session",
      "duration_minutes": 120,
      "buffer_minutes": 20,
      "active": true,
      "staff_ids": ["staff-1"],
      "price": 300.00
    }
  ]
}
```

### Adding a Service

```bash
python tools/add_service.py \
  --service-id "new-service" \
  --name "New Service" \
  --duration 45 \
  --buffer 10 \
  --price 100 \
  --staff "staff-1,staff-2"
```

### Updating a Service

```bash
python tools/update_service.py \
  --service-id "consultation" \
  --duration 45 \
  --price 85
```

### Deactivating a Service

```bash
python tools/update_service.py \
  --service-id "old-service" \
  --active false
```

## Business Hours Configuration

Define when your business is open and accepts appointments.

### Hours Schema

```json
{
  "pk": "BUS#default",
  "sk": "TYPE#hours",
  "hours": [
    {
      "day_of_week": 1,
      "open_time": "09:00",
      "close_time": "17:00",
      "breaks": [
        {
          "start": "12:00",
          "end": "13:00"
        }
      ]
    }
  ],
  "timezone": "America/New_York",
  "updated_at": "2024-10-20T12:00:00Z"
}
```

### Hours Fields

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| day_of_week | number | Yes | 0=Monday, 1=Tuesday, ... 6=Sunday |
| open_time | string | Yes | Opening time (HH:MM, 24-hour) |
| close_time | string | Yes | Closing time (HH:MM, 24-hour) |
| breaks | array | No | Break periods (start/end times) |

### Example Schedules

#### Standard Business Hours (Mon-Fri, 9-5)

```json
{
  "hours": [
    {"day_of_week": 0, "open_time": "09:00", "close_time": "17:00"},
    {"day_of_week": 1, "open_time": "09:00", "close_time": "17:00"},
    {"day_of_week": 2, "open_time": "09:00", "close_time": "17:00"},
    {"day_of_week": 3, "open_time": "09:00", "close_time": "17:00"},
    {"day_of_week": 4, "open_time": "09:00", "close_time": "17:00"}
  ]
}
```

#### Extended Hours with Lunch Break

```json
{
  "hours": [
    {
      "day_of_week": 0,
      "open_time": "08:00",
      "close_time": "18:00",
      "breaks": [{"start": "12:00", "end": "13:00"}]
    },
    {
      "day_of_week": 1,
      "open_time": "08:00",
      "close_time": "18:00",
      "breaks": [{"start": "12:00", "end": "13:00"}]
    }
  ]
}
```

#### 24/7 Service

```json
{
  "hours": [
    {"day_of_week": 0, "open_time": "00:00", "close_time": "23:59"},
    {"day_of_week": 1, "open_time": "00:00", "close_time": "23:59"},
    {"day_of_week": 2, "open_time": "00:00", "close_time": "23:59"},
    {"day_of_week": 3, "open_time": "00:00", "close_time": "23:59"},
    {"day_of_week": 4, "open_time": "00:00", "close_time": "23:59"},
    {"day_of_week": 5, "open_time": "00:00", "close_time": "23:59"},
    {"day_of_week": 6, "open_time": "00:00", "close_time": "23:59"}
  ]
}
```

### Updating Hours

```bash
python tools/update_hours.py --file config/hours.json
```

## Routing Configuration

Control how appointments are assigned to staff and how calls are routed.

### Routing Schema

```json
{
  "pk": "BUS#default",
  "sk": "TYPE#routing",
  "routing": {
    "default_staff": "staff-1",
    "allow_staff_preference": true,
    "load_balancing": "round_robin",
    "handoff_threshold": 0.4,
    "max_reprompts": 2,
    "enable_human_handoff": true
  },
  "updated_at": "2024-10-20T12:00:00Z"
}
```

### Routing Fields

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| default_staff | string | null | Default staff member if no preference |
| allow_staff_preference | boolean | true | Allow customers to request specific staff |
| load_balancing | string | "round_robin" | Algorithm: `round_robin`, `least_busy`, `random` |
| handoff_threshold | number | 0.4 | Lex confidence below which to offer handoff |
| max_reprompts | number | 2 | Max times to re-ask before handoff |
| enable_human_handoff | boolean | true | Whether to offer transfer to human |

### Load Balancing Strategies

**Round Robin**: Distribute appointments evenly across staff
**Least Busy**: Assign to staff member with fewest appointments
**Random**: Random assignment

### Updating Routing

```bash
python tools/update_routing.py \
  --default-staff "staff-2" \
  --load-balancing "least_busy" \
  --handoff-threshold 0.3
```

## Multi-Business Configuration

Support multiple business units with separate configurations.

### Example: Multiple Locations

```json
// Location 1
{
  "pk": "BUS#location-downtown",
  "sk": "TYPE#services",
  "name": "Downtown Office",
  "timezone": "America/New_York",
  "services": [...]
}

// Location 2
{
  "pk": "BUS#location-uptown",
  "sk": "TYPE#services",
  "name": "Uptown Office",
  "timezone": "America/New_York",
  "services": [...]
}
```

### Selecting Business in Call Flow

Update Lambda environment variable:
```bash
BUSINESS_ID=location-downtown
```

Or pass dynamically based on phone number or IVR selection.

## Reminder Configuration

Configure appointment reminder notifications.

### Reminder Settings

Set via Lambda environment variables or DynamoDB config:

```json
{
  "pk": "BUS#default",
  "sk": "TYPE#reminders",
  "reminders": {
    "enabled": true,
    "channels": ["sms", "email"],
    "schedule": [
      {"offset_hours": 24, "channel": "sms"},
      {"offset_hours": 24, "channel": "email"},
      {"offset_hours": 2, "channel": "sms"}
    ],
    "templates": {
      "sms_24h": "Hi {name}, reminder: {service} tomorrow at {time}. Code: {code}",
      "sms_2h": "Hi {name}, your {service} is in 2 hours at {time}. Code: {code}"
    }
  }
}
```

### Template Variables

Available in reminder templates:
- `{name}`: Customer name
- `{service}`: Service name
- `{time}`: Appointment time
- `{date}`: Appointment date
- `{code}`: Confirmation code
- `{phone}`: Business phone number

## Advanced Configuration

### Slot Granularity

Control appointment slot intervals (default: 15 minutes):

```json
{
  "routing": {
    "slot_interval_minutes": 15
  }
}
```

### Concurrent Appointments

Allow multiple appointments at the same time (different staff):

```json
{
  "routing": {
    "max_concurrent_per_staff": 1,
    "max_concurrent_total": 5
  }
}
```

### Booking Window

Limit how far in advance customers can book:

```json
{
  "routing": {
    "min_advance_hours": 2,
    "max_advance_days": 60
  }
}
```

### Cancellation Policy

```json
{
  "policies": {
    "cancellation_deadline_hours": 24,
    "allow_reschedule": true,
    "require_confirmation_code": true
  }
}
```

## Configuration Management Tools

### Export Current Config

```bash
python tools/export_config.py --business-id default --output config-backup.json
```

### Import Config

```bash
python tools/import_config.py --business-id default --input new-config.json
```

### Validate Config

```bash
python tools/validate_config.py --file config.json
```

### Migration

```bash
python tools/migrate_config.py --from v1 --to v2
```

## Environment-Specific Configuration

### Development

```json
{
  "environment": "dev",
  "debug_mode": true,
  "mock_reminders": true,
  "test_phone_numbers": ["+15551234567"]
}
```

### Production

```json
{
  "environment": "prod",
  "debug_mode": false,
  "mock_reminders": false,
  "rate_limiting": {
    "enabled": true,
    "max_requests_per_hour": 100
  }
}
```

## Best Practices

1. **Version Control**: Keep config in Git (redact secrets)
2. **Testing**: Test changes in dev before prod
3. **Backups**: Export config before major changes
4. **Documentation**: Document custom configuration
5. **Validation**: Always validate before import
6. **Gradual Rollout**: Test with limited traffic first

## Troubleshooting

### No Available Slots

Check:
- Business hours configured correctly
- Services are active
- Timezone is correct
- No overlapping appointments

### Wrong Time Zone

```bash
python tools/update_config.py --timezone "America/Los_Angeles"
```

### Service Not Appearing

Ensure:
- Service `active: true`
- Service has at least one staff member
- Lex bot updated with new service type

## Support

For configuration assistance:
- Documentation: `docs/`
- Example configs: `config/examples/`
- Support: [Your support contact]


