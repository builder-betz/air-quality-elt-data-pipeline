FROM python:3.9

WORKDIR /app 

COPY requirements.txt .

RUN pip install -r requirements.txt 

COPY /app/elt_project elt_project

CMD ["python", "-m", "elt_project.pipelines.air_quality"]
