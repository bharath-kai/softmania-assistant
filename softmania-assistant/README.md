# SoftMania Assistant

A self-hosted AI chatbot that answers questions using content exclusively from the SoftMania website (https://splunk.softmania.in). The assistant provides friendly, conversational responses with strict source citations and never calls external LLM services.

## Features

- **Self-hosted**: Runs entirely on your infrastructure with no external API calls
- **Source-anchored responses**: Every answer includes citations from the SoftMania website
- **Friendly conversation**: Chat-like interface with natural, helpful responses
- **Automated crawling**: Scheduled website crawling to keep content up-to-date
- **Advanced search**: FTS5-powered search with custom ranking algorithms
- **Template responses**: Natural language generation using conversation templates
- **Admin dashboard**: Comprehensive management interface for monitoring and control
- **Docker deployment**: Easy deployment with Docker Compose

## Architecture

1. **Web Crawler**: Periodically crawls the SoftMania website and extracts content
2. **Search Engine**: FTS5-based full-text search with custom relevance scoring
3. **Response Engine**: Template-based natural language generation with query classification
4. **API Backend**: FastAPI-based REST API with health monitoring and admin endpoints
5. **React Frontend**: Clean, mobile-responsive chat interface
6. **Docker Deployment**: Multi-service orchestration with health checks and persistence

## Quick Start

### Prerequisites

- Docker and Docker Compose
- 2GB+ available RAM
- 5GB+ available disk space

### Installation

1. **Clone the repository**
   \`\`\`bash
   git clone <repository-url>
   cd softmania-assistant
   \`\`\`

2. **Configure environment**
   \`\`\`bash
   cp .env.example .env
   # Edit .env with your settings, especially ADMIN_TOKEN
   \`\`\`

3. **Deploy with Docker**
   \`\`\`bash
   ./scripts/deploy.sh
   \`\`\`

4. **Access the application**
   - Frontend: http://localhost:3000
   - API: http://localhost:8000
   - API Documentation: http://localhost:8000/docs
   - Admin Panel: http://localhost:8000/admin/

### Manual Setup

If you prefer to run without Docker:

1. **Backend Setup**
   \`\`\`bash
   cd backend
   pip install -r requirements.txt
   python app.py
   \`\`\`

2. **Frontend Setup**
   \`\`\`bash
   cd frontend
   npm install
   npm run dev
   \`\`\`

3. **Start Crawler**
   \`\`\`bash
   cd backend
   python crawler.py --site-root https://splunk.softmania.in
   \`\`\`

## Configuration

Key environment variables in `.env`:

\`\`\`bash
# Site to crawl
SITE_ROOT=https://splunk.softmania.in

# Admin authentication
ADMIN_TOKEN=your-secure-admin-token

# Crawler settings
MAX_PAGES=1000
CRAWL_DELAY=1.0
CRAWL_FREQUENCY=0 2 * * *

# Rate limiting
RATE_LIMIT_PER_MINUTE=30
\`\`\`

## Usage

### User Interface

1. **Ask Questions**: Type questions about Splunk courses, training, labs, or contact information
2. **View Sources**: Every response includes clickable source links
3. **Follow Suggestions**: Use suggested follow-up questions to explore topics
4. **Mobile Friendly**: Works seamlessly on desktop and mobile devices

### Admin Interface

Access admin endpoints with your admin token:

- **Crawl Management**: `/admin/crawl/status`, `/admin/crawl/start`
- **Content Management**: `/admin/pages`, `/admin/pages/{id}`
- **System Monitoring**: `/admin/stats/system`, `/admin/health/detailed`
- **Configuration**: `/admin/config`

### API Usage

\`\`\`bash
# Query the assistant
curl -X POST "http://localhost:8000/v1/query" \
  -H "Content-Type: application/json" \
  -d '{"q": "What Splunk courses do you offer?"}'

# Trigger manual crawl
curl -X POST "http://localhost:8000/v1/reindex?admin_token=YOUR_TOKEN"

# Check system health
curl "http://localhost:8000/health"
\`\`\`

## Management Commands

Use the included Makefile for common operations:

\`\`\`bash
make start          # Start all services
make stop           # Stop all services
make logs           # View logs
make backup         # Create backup
make crawl          # Trigger manual crawl
make status         # Check service status
\`\`\`

## Monitoring

### Health Checks

- **Basic Health**: `GET /health`
- **Detailed Health**: `GET /admin/health/detailed?admin_token=TOKEN`
- **System Info**: `GET /v1/info`

### Logs

\`\`\`bash
# View all logs
docker-compose logs -f

# View specific service logs
docker-compose logs -f backend
docker-compose logs -f crawler
docker-compose logs -f frontend
\`\`\`

### Metrics

The admin interface provides:
- Crawl status and statistics
- Search performance metrics
- System resource usage
- Database size and health

## Backup and Restore

### Create Backup

\`\`\`bash
./scripts/backup.sh
\`\`\`

### Restore from Backup

\`\`\`bash
./scripts/restore.sh backups/softmania_backup_YYYYMMDD_HHMMSS.tar.gz
\`\`\`

## Troubleshooting

### Common Issues

1. **Crawl Not Starting**
   - Check SITE_ROOT is accessible
   - Verify admin token is correct
   - Check crawler service logs

2. **No Search Results**
   - Ensure crawl has completed successfully
   - Check database has pages: `GET /v1/info`
   - Verify FTS5 index is populated

3. **Frontend Not Loading**
   - Check API_URL in frontend environment
   - Verify backend is running and healthy
   - Check CORS configuration

### Debug Mode

Run in development mode for detailed logging:

\`\`\`bash
make dev
\`\`\`

## Security

- **Admin Authentication**: All admin endpoints require token authentication
- **Rate Limiting**: API requests are rate-limited to prevent abuse
- **CORS Protection**: Frontend-backend communication is properly secured
- **Input Validation**: All user inputs are validated and sanitized
- **No External Calls**: System never makes outbound requests except to configured site

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## License

This project is licensed under the MIT License. See LICENSE file for details.

## Support

For issues and questions:
1. Check the troubleshooting section
2. Review the logs for error messages
3. Open an issue on the repository
4. Contact the development team

---

**Note**: This assistant only provides information from the SoftMania website. For the most current information, always refer to the official website at https://splunk.softmania.in.
