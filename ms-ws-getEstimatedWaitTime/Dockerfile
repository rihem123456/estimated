# Image à utiliser avec le moins de vulnérabilité sur tous nos SERVICES
FROM dame-core-docker-scratch.artifactory.tools.digital.engie.com/docker-template-ms-python:3.12-rev01
ENV LANG=C.UTF-8 LC_ALL=C.UTF-8 PYTHONUNBUFFERED=1

# Copie le fichier requirements.txt à la racine du répertoire de l'image Docker.
COPY requirements.txt /

# Mise à jour de pip et installation des dépendances Python
RUN pip install --no-cache-dir -r /requirements.txt

# Copie du code de l'application vers le répertoire /app/app dans l'image Docker.
COPY ./app /app/app
RUN chown -R dame:appgroup /app

# Définir à nouveau les permissions à l'utilisateur dame et le groupe appgroup
USER dame

# Définition de PYTHONPATH
ENV PYTHONPATH=/app

# Définit le répertoire de travail de l'image Docker à /app.
WORKDIR /app

# Définit la commande par défaut à exécuter lorsque le conteneur démarre.
CMD ["gunicorn", "-b", "0.0.0.0:8080", "-k", "uvicorn.workers.UvicornWorker", "-w", "5", "app.main:app"]
