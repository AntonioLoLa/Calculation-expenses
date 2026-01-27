# Frequently Asked Questions

## AI & Ollama

### Why doesn't AI work even though I set `AI_ENABLED=true`?

**Common reasons:**

1. **Ollama isn't running**
   - Solution: Run `ollama serve` in a terminal on your machine
   - Make sure it's listening on `http://localhost:11434`

2. **Docker can't reach Ollama**
   - Solution: Use `host.docker.internal:11434` (already configured)
   - On Linux, use `172.17.0.1:11434` instead

3. **Model not downloaded**
   - Solution: `ollama pull llama2` (or your preferred model)
   - Common models: `llama2`, `mistral`, `llama3.1`

4. **Streamlit cached old settings**
   - Solution: Clear cache and restart
   - Run: `docker-compose down` and `docker-compose up`

### How do I know if AI is working?

After uploading a file:
- ✅ If you see a section "🤖 AI Analysis" with text → AI is working
- ❌ If you don't see it → AI is disabled or Ollama is unavailable

Check logs: `docker-compose logs api | grep -i ollama`

### Can I use a different AI model?

Yes! Edit `app/services/ai.py`:

```python
MODEL_NAME = "mistral"  # Change this line
```

Then run: `ollama pull mistral` and restart Docker.

Available models: https://ollama.ai/library

---

## Configuration & Environment

### What's the difference between `.env` and `.env.example`?

- **`.env`** - Your local secrets (ignored by git)
- **`.env.example`** - Template for users (tracked in git)

Copy `.env.example` to `.env` and customize:
```bash
cp .env.example .env
```

### Do I need to restart Docker after changing `.env`?

**YES**, always restart:

```bash
docker-compose down
docker-compose up
```

Why? Docker reads `.env` at startup. Changes won't apply until containers restart.

### What if I accidentally commit `.env`?

Remove it from history:
```bash
git rm --cached .env
git commit -m "Remove .env from tracking"
```

---

## File Upload & Parsing

### What file formats are supported?

- ✅ **CSV** (semicolon-separated, European format)
- ✅ **Excel** (`.xlsx` files)
- ❌ PDF, ODS, or other formats

### Why aren't my transactions recognized?

Possible reasons:

1. **Bank not supported** - Use "Generic" bank option
2. **Wrong format** - Ensure CSV has columns: `Concepto`, `Fecha`, `Importe`
3. **Encoding issues** - Save CSV as UTF-8
4. **Delimiters** - Should be semicolon (`;`), not comma

### Why are amounts showing wrong signs?

The app corrects signs based on keywords:
- `BIZUM RECIBIDO` → Always positive (income)
- `BIZUM ENVIADO` → Always negative (expense)

If your bank uses different keywords, edit `app/services/bank_config.py`.

### What's the file size limit?

Default: **5 MB**

Change in `.env`:
```bash
MAX_UPLOAD_MB=10
```

---

## Multi-Bank Support

### How do I add my bank?

1. Open `app/services/bank_config.py`
2. Add an entry in `BANK_CONFIGS`:

```python
"mybank": {
    "name": "My Bank Name",
    "income_keywords": ["ingreso", "salary", "transfer"],
    "expense_keywords": ["payment", "cargo", "withdrawal"],
    "categories": {
        "groceries": ["mercadona", "carrefour"],
        "transport": ["uber", "bus", "taxi"],
        # ... more categories
    },
},
```

3. Restart Docker
4. Bank appears in UI dropdown

See [BANKS.md](BANKS.md) for detailed examples.

### How do I customize categories for my bank?

Edit the `categories` dict in `app/services/bank_config.py`:

```python
"restaurants": ["pizza hut", "mcdonald", "local cafe"],
"shopping": ["amazon", "zalando", "ikea"],
```

Add or remove keywords as needed. Restart Docker for changes to take effect.

---

## Docker & Deployment

### How do I stop the application?

```bash
docker-compose down
```

This stops and removes all containers but keeps data.

### How do I see what's happening?

```bash
# All logs
docker-compose logs

# Just API
docker-compose logs api

# Just UI
docker-compose logs ui

# Follow logs (live)
docker-compose logs -f api
```

### Can I run this without Docker?

Yes, but not recommended for production. Locally:

```bash
# Install dependencies
pip install -r requirements.txt

# Run API
uvicorn app.main:app --reload

# In another terminal, run UI
streamlit run ui/streamlit_app.py
```

### How do I deploy this?

Options:
1. **VPS** - Install Docker, clone repo, run `docker-compose up`
2. **Heroku** - Requires `Procfile` and buildpacks (not included)
3. **Cloud** - AWS, Google Cloud, Azure with containerization

This project is designed for **self-hosted** deployments.

---

## Testing & Development

### How do I run tests?

```bash
# With Docker
docker-compose run api pytest tests/ -v

# Locally (if dependencies installed)
pytest tests/ -v
```

### How do I add new tests?

Add test functions to `tests/test_*.py`:

```python
def test_my_feature():
    assert some_function() == expected_result
```

Run with `pytest tests/ -v`

### Where are the logs stored?

Docker logs are temporary (stored in Docker daemon). To persist:

```bash
docker-compose logs api > api.log
```

---

## Performance & Issues

### Why is it slow?

- **First run**: Downloading Docker images (normal)
- **Large files**: 5,000+ transactions may take 5-10 seconds
- **AI enabled**: AI summary takes 1-3 seconds (depends on model)

### The app won't start

1. Check port conflicts:
   ```bash
   # Windows/PowerShell
   netstat -ano | findstr :8000
   netstat -ano | findstr :8501
   ```

2. Check Docker logs:
   ```bash
   docker-compose logs
   ```

3. Rebuild:
   ```bash
   docker-compose up --build
   ```

### Streamlit says "App not responding"

Usually a temporary issue. Try:

```bash
docker-compose restart ui
```

### Out of memory errors

Reduce file size or increase Docker memory limit in Docker Desktop settings.

---

## Security

### Is my data safe?

- ✅ Files processed locally (never uploaded)
- ✅ No registration or login needed
- ✅ No personal data stored
- ✅ Optional AI runs locally with Ollama

### What about the API URL in `.env`?

- For **Docker**: Use `http://api:8000/analyze` (internal network)
- For **external deployments**: Use your API domain

Example for Render.com:
```bash
API_URL=https://your-app-name.onrender.com/analyze
```

---

## Troubleshooting Checklist

| Problem | Solution |
|---------|----------|
| Docker won't start | Run `docker-compose pull` then `docker-compose up` |
| Port 8000 in use | Change in `docker-compose.yml` or kill process using port |
| AI not working | Check `ollama serve` is running, see "AI & Ollama" section |
| Transactions wrong | Check bank selection, review [BANKS.md](BANKS.md) |
| File won't upload | Check format (CSV/XLSX), delimiters, file size |
| Tests failing | Run `docker-compose up --build` to rebuild cleanly |
| .env changes ignored | Run `docker-compose down` then `docker-compose up` |

---

## Getting Help

1. **Check logs**: `docker-compose logs`
2. **Read**: [BANKS.md](BANKS.md) for bank-specific help
3. **Review**: `app/services/bank_config.py` for configuration examples
4. **API docs**: Visit `http://localhost:8000/docs` (Swagger UI)

---

## Performance Tips

### Optimize for speed

1. Disable AI if not needed: `AI_ENABLED=false`
2. Use a lighter model: `ollama pull mistral` instead of `llama3.1`
3. Limit file size to < 1,000 transactions for quick analysis

### Reduce resource usage

1. Reduce uploaded file size
2. Disable Docker buildkit if slow: `DOCKER_BUILDKIT=0`
3. Use lighter base image in Dockerfile

---

## Common Errors Explained

### `ConnectionError: Cannot connect to Ollama`
- Ollama not running
- Solution: `ollama serve`

### `Module not found: app.services.bank_config`
- Dockerfile not built correctly
- Solution: `docker-compose up --build`

### `Port 8000 already in use`
- Another app using port 8000
- Solution: Change port in `docker-compose.yml`

### `FileNotFoundError: .env`
- `.env` doesn't exist
- Solution: `cp .env.example .env`

---

**More questions? Check the main [README.md](../README.md) or [BANKS.md](BANKS.md).**
4. Si no ves esa sección → Necesitas reiniciar

---

## 📂 Estructura de requirements.txt

### Antes (Problema)
```
requirements.txt (raíz)        ← Usado por docker-compose
app/requirements.txt           ← Duplicado
ui/requirements.txt            ← Duplicado
```

### Ahora (Solucionado ✅)
```
requirements.txt (raíz)        ← Único, usado por docker-compose
```

**Por qué:** Docker solo necesita UN archivo requirements.txt en la raíz. Los duplicados causaban confusión.

---

## 🗑️ Archivos Eliminados

```bash
❌ .env.example          ← Eliminado (no es necesario)
❌ app/requirements.txt  ← Eliminado (duplicado)
❌ ui/requirements.txt   ← Eliminado (duplicado)
```

**Razón:** Con un solo `requirements.txt` en la raíz es más fácil de mantener y Docker funciona mejor.

---

## ✅ Validación Final

```bash
# Verificar que los tests pasan
docker-compose run api pytest tests/ -v
# Resultado esperado: 1 passed

# Verificar que el API está vivo
curl http://localhost:8000/health
# Resultado: {"status": "ok"}

# Verificar que los bancos están disponibles
curl http://localhost:8000/banks
# Resultado: lista de bancos
```

---

## 🚀 Comandos Útiles

```bash
# Ver logs en tiempo real
docker-compose logs -f ui
docker-compose logs -f api

# Ejecutar tests
docker-compose run api pytest tests/ -v

# Acceder a la terminal del contenedor
docker-compose exec api bash

# Limpiar todo
docker-compose down -v  # -v elimina volúmenes
```

---

## 💾 Configuración Recomendada para `.env`

```bash
# Enable AI summaries with Ollama
AI_ENABLED=true

# Max file size
MAX_UPLOAD_MB=5

## Multi-Bank Support

### How do I add my bank?

1. Open `app/services/bank_config.py`
2. Add an entry in `BANK_CONFIGS`:

```python
"mybank": {
    "name": "My Bank Name",
    "income_keywords": ["ingreso", "salary", "transfer"],
    "expense_keywords": ["payment", "cargo", "withdrawal"],
    "categories": {
        "groceries": ["mercadona", "carrefour"],
        "transport": ["uber", "bus", "taxi"],
        # ... more categories
    },
},
```

3. Restart Docker
4. Bank appears in UI dropdown

See [BANKS.md](BANKS.md) for detailed examples.

### How do I customize categories for my bank?

Edit the `categories` dict in `app/services/bank_config.py`:

```python
"restaurants": ["pizza hut", "mcdonald", "local cafe"],
"shopping": ["amazon", "zalando", "ikea"],
```

Add or remove keywords as needed. Restart Docker for changes to take effect.

---

## Docker & Deployment

### How do I stop the application?

```bash
docker-compose down
```

This stops and removes all containers but keeps data.

### How do I see what's happening?

```bash
# All logs
docker-compose logs

# Just API
docker-compose logs api

# Just UI
docker-compose logs ui

# Follow logs (live)
docker-compose logs -f api
```

### Can I run this without Docker?

Yes, but not recommended for production. Locally:

```bash
# Install dependencies
pip install -r requirements.txt

# Run API
uvicorn app.main:app --reload

# In another terminal, run UI
streamlit run ui/streamlit_app.py
```

### How do I deploy this?

Options:
1. **VPS** - Install Docker, clone repo, run `docker-compose up`
2. **Heroku** - Requires `Procfile` and buildpacks (not included)
3. **Cloud** - AWS, Google Cloud, Azure with containerization

This project is designed for **self-hosted** deployments.

---

## Testing & Development

### How do I run tests?

```bash
# With Docker
docker-compose run api pytest tests/ -v

# Locally (if dependencies installed)
pytest tests/ -v
```

### How do I add new tests?

Add test functions to `tests/test_*.py`:

```python
def test_my_feature():
    assert some_function() == expected_result
```

Run with `pytest tests/ -v`

### Where are the logs stored?

Docker logs are temporary (stored in Docker daemon). To persist:

```bash
docker-compose logs api > api.log
```

---

## Performance & Issues

### Why is it slow?

- **First run**: Downloading Docker images (normal)
- **Large files**: 5,000+ transactions may take 5-10 seconds
- **AI enabled**: AI summary takes 1-3 seconds (depends on model)

### The app won't start

1. Check port conflicts:
   ```bash
   # Windows/PowerShell
   netstat -ano | findstr :8000
   netstat -ano | findstr :8501
   ```

2. Check Docker logs:
   ```bash
   docker-compose logs
   ```

3. Rebuild:
   ```bash
   docker-compose up --build
   ```

### Streamlit says "App not responding"

Usually a temporary issue. Try:

```bash
docker-compose restart ui
```

### Out of memory errors

Reduce file size or increase Docker memory limit in Docker Desktop settings.

---

## Security

### Is my data safe?

- ✅ Files processed locally (never uploaded)
- ✅ No registration or login needed
- ✅ No personal data stored
- ✅ Optional AI runs locally with Ollama

### What about the API URL in `.env`?

- For **Docker**: Use `http://api:8000/analyze` (internal network)
- For **external deployments**: Use your API domain

Example for Render.com:
```bash
API_URL=https://your-app-name.onrender.com/analyze
```

---

## Troubleshooting Checklist

| Problem | Solution |
|---------|----------|
| Docker won't start | Run `docker-compose pull` then `docker-compose up` |
| Port 8000 in use | Change in `docker-compose.yml` or kill process using port |
| AI not working | Check `ollama serve` is running, see "AI & Ollama" section |
| Transactions wrong | Check bank selection, review [BANKS.md](BANKS.md) |
| File won't upload | Check format (CSV/XLSX), delimiters, file size |
| Tests failing | Run `docker-compose up --build` to rebuild cleanly |
| .env changes ignored | Run `docker-compose down` then `docker-compose up` |

---

## Getting Help

1. **Check logs**: `docker-compose logs`
2. **Read**: [BANKS.md](BANKS.md) for bank-specific help
3. **Review**: `app/services/bank_config.py` for configuration examples
4. **API docs**: Visit `http://localhost:8000/docs` (Swagger UI)

---

## Performance Tips

### Optimize for speed

1. Disable AI if not needed: `AI_ENABLED=false`
2. Use a lighter model: `ollama pull mistral` instead of `llama3.1`
3. Limit file size to < 1,000 transactions for quick analysis

### Reduce resource usage

1. Reduce uploaded file size
2. Disable Docker buildkit if slow: `DOCKER_BUILDKIT=0`
3. Use lighter base image in Dockerfile

---

## Common Errors Explained

### `ConnectionError: Cannot connect to Ollama`
- Ollama not running
- Solution: `ollama serve`

### `Module not found: app.services.bank_config`
- Dockerfile not built correctly
- Solution: `docker-compose up --build`

### `Port 8000 already in use`
- Another app using port 8000
- Solution: Change port in `docker-compose.yml`

### `FileNotFoundError: .env`
- `.env` doesn't exist
- Solution: `cp .env.example .env`

---

**More questions? Check the main [README.md](../README.md) or [BANKS.md](BANKS.md).**
