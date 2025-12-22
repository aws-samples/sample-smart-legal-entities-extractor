# Extraction Workflow

This readme is still a wip

## Running locally

You will need to pass AWS creds to the locally running container. The easiest way is to create a `.env` file with
your aws creds (AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY and AWS_SESSION_TOKEN).

From the container's root directory, that is, where the Dockerfile is located, run:

```bash
docker build -t workflow .
docker run -it -e INPUT_BUCKET=<NAME_OF_BUCKET> -e TASK_TOKEN=anything -e TASK_INPUT='{"s3key":"<KEY_OF_S3_PDF_CONTRACT>"}' --env-file .env workflow
```

You will get an error in the end because it will try to send the results to a non-existing stepfunctions execution named "anything".

## Running tests

From the container's root dir (that is, where the pyproject.toml is)

```
poetry run pytest
```