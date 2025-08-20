# BDC Web Application Backend

FastAPI backend for the BDC Web Application with optimized database queries and connection pooling.

## Features

- **FastAPI Framework**: Modern, fast web framework with automatic API documentation
- **PostgreSQL Integration**: Optimized connection pooling for read-heavy workloads
- **Read-Only Access**: Secure database access with read-only transactions
- **Comprehensive Logging**: Request/response logging with correlation IDs
- **Security Middleware**: IP validation and security headers
- **Export Functionality**: Dynamic SQL generation for data export
- **Health Checks**: Built-in health monitoring endpoints

## Quick Start

### Prerequisites

- Python 3.8+
- PostgreSQL 15+
- Access to BDC database with read-only permissions

### Installation

1. **Clone the repository and navigate to backend directory**
   ```bash
   cd backend
   ```

2. **Create virtual environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment variables**
   ```bash
   # Copy config.env to .env and update with your database credentials
   cp config.env .env
   ```

5. **Start the development server**
   ```bash
   python start.py
   ```

The API will be available at:
- **API**: http://localhost:8000
- **Documentation**: http://localhost:8000/docs
- **Health Check**: http://localhost:8000/healthz

## API Endpoints

### States
- `GET /api/v1/states` - Get all states
- `GET /api/v1/states/{state_name}/info` - Get state information

### Counties
- `GET /api/v1/counties?state_name={state}` - Get counties for a state
- `GET /api/v1/counties/{county_name}/info` - Get county information
- `GET /api/v1/counties/search` - Search counties

### Fields
- `GET /api/v1/fields/raw?state_name={state}` - Get raw fields for state table
- `GET /api/v1/fields/additional` - Get additional fields
- `GET /api/v1/fields/search` - Search fields
- `GET /api/v1/fields/sample-values` - Get sample values

### Export
- `POST /api/v1/export` - Export data with selected parameters
- `GET /api/v1/export/{export_id}/status` - Get export status

## Database Schema

The application connects to the following tables in `bdc_schema_dev`:

### Core Tables
- `dim_states_detail` - State information
- `dim_county_details` - County information with FIPS codes
- `bdc_web_add_fields` - Additional field definitions

### State-Specific Tables
- `bdc_al`, `bdc_fl`, `bdc_ak`, etc. - State-specific BDC data tables

### Logging Tables
- `request_log` - API request logging
- `event_log` - Application events
- `audit_log` - Audit trail
- `export_job` - Export job tracking

## Performance Optimizations

### Connection Pooling
- **Pool Size**: 20 connections (increased for concurrency)
- **Max Overflow**: 30 connections (for peak loads)
- **Connection Recycle**: 30 minutes
- **Connection Timeout**: 30 seconds
- **Pre-ping**: Enabled for connection validation

### Query Optimization
- **JOINs over Subqueries**: Used for better performance
- **Indexed Columns**: Leverages existing database indexes
- **Read-Only Transactions**: Prevents accidental writes
- **Connection Reuse**: Efficient session management

### Caching Strategy
- **Database Level**: Leverages PostgreSQL query cache
- **Application Level**: Connection pooling reduces overhead
- **Future**: Redis caching for frequently accessed data

## Security Features

### Database Security
- **Read-Only Access**: All transactions are read-only
- **Connection Encryption**: Uses encrypted database connections
- **Credential Management**: Environment variable-based secrets

### API Security
- **IP Validation**: Middleware validates client IP addresses
- **Security Headers**: XSS protection, content type options
- **CORS Configuration**: Controlled cross-origin access
- **Input Validation**: Pydantic models for request validation

## Monitoring and Logging

### Health Checks
- **Endpoint**: `/healthz`
- **Database**: Connection status verification
- **Response Time**: Performance monitoring

### Logging
- **Request Logging**: All API requests with correlation IDs
- **Error Logging**: Comprehensive error tracking
- **Database Logging**: Query execution monitoring
- **Performance Logging**: Response time tracking

## Development Guidelines

### Code Style
- **Type Hints**: All functions use type annotations
- **Docstrings**: Comprehensive documentation
- **Error Handling**: Proper exception handling with logging
- **Comments**: Clear, descriptive comments

### Testing
- **Unit Tests**: Pytest framework
- **Integration Tests**: Database integration testing
- **API Tests**: FastAPI test client

### Database Queries
- **Parameterized Queries**: Prevents SQL injection
- **Optimized Joins**: Efficient data retrieval
- **Index Usage**: Leverages existing database indexes
- **Connection Management**: Proper session handling

## Deployment

### Production Considerations
- **Environment Variables**: Secure credential management
- **Logging**: Structured logging for production
- **Monitoring**: Health check endpoints
- **Scaling**: Horizontal scaling with load balancers

### Docker Deployment
```bash
# Build image
docker build -t bdc-backend .

# Run container
docker run -p 8000:8000 --env-file .env bdc-backend
```

## Troubleshooting

### Common Issues

1. **Database Connection Failed**
   - Check database credentials in `.env`
   - Verify network connectivity
   - Ensure VPN access if required

2. **Import Errors**
   - Verify Python path configuration
   - Check virtual environment activation
   - Install missing dependencies

3. **Performance Issues**
   - Monitor connection pool usage
   - Check database query performance
   - Review logging for bottlenecks

### Debug Mode
Enable debug mode in `.env`:
```
DEBUG=True
LOG_LEVEL=DEBUG
```

This will provide:
- Detailed error messages
- SQL query logging
- Request/response details

## Contributing

1. Follow the established code style
2. Add comprehensive tests
3. Update documentation
4. Use meaningful commit messages
5. Test thoroughly before submitting

## License

This project is proprietary and confidential.
