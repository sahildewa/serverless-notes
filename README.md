# Serverless Notes App on AWS

A fully serverless notes application built and deployed on AWS. The website is served privately from S3 through CloudFront, and an HTTP API built with API Gateway, Lambda and DynamoDB lets users add, view and delete notes. There are no servers to manage.

![Live website](images/01-webpage.png)

---

## Table of Contents

1. [Overview](#1-overview)
2. [How This Project Was Built](#2-how-this-project-was-built)
3. [Architecture](#3-architecture)
4. [AWS Services Used](#4-aws-services-used)
5. [How a Request Flows](#5-how-a-request-flows)
6. [API Reference](#6-api-reference)
7. [Project Structure](#7-project-structure)
8. [Deployment Walkthrough](#8-deployment-walkthrough)
9. [Proof of Deployment](#9-proof-of-deployment)
10. [Security Decisions](#10-security-decisions)
11. [Challenges and What I Learned](#11-challenges-and-what-i-learned)
12. [Future Improvements](#12-future-improvements)
13. [Author](#13-author)

---

## 1. Overview

My earlier projects (CloudMart, StudyHubs and CloudPhotoVault) all run PHP applications on EC2. This project is deliberately different. It shows the other major way of building on AWS: an event-driven, serverless design where each service does one job and AWS runs the infrastructure.

**What the app does**

- Add a note from the web page
- List all saved notes, newest first
- Delete any note

**What it demonstrates**

- Serverless architecture with Lambda, API Gateway and DynamoDB
- A private S3 bucket served only through CloudFront using Origin Access Control
- Least-privilege IAM permissions
- CORS configuration for a browser app calling a separate API
- Configuration through environment variables, with no hardcoded values

---

## 2. How This Project Was Built

To be transparent: my Python knowledge is basic, so the application code (the Lambda function and the website files) was written with the help of AI coding tools.

**What I did myself:**

- Designed the architecture and chose the services
- Deployed and connected every AWS service by hand in the console
- Created the DynamoDB table and wrote the IAM permissions
- Configured the Lambda environment variable, API Gateway routes and CORS
- Set up the private S3 bucket and the CloudFront distribution with Origin Access Control
- Tested each layer, found the faults (see section 11) and fixed them

This project shows my cloud design and deployment skills, which is the part I am building a career in.

---

## 3. Architecture

The diagram below shows the two separate request paths: CloudFront serves the website files from the private S3 bucket through Origin Access Control, while API Gateway routes notes requests to Lambda and DynamoDB.

![Serverless Notes App AWS architecture](images/Arhitecture%20diagram.png)

The Lambda function reaches DynamoDB through an IAM execution role that allows only the actions it needs, on the `notes` table.

---

## 4. AWS Services Used

| Service | Role in this project |
|---|---|
| Amazon S3 | Stores the static website files in a private bucket |
| Amazon CloudFront | Delivers the site over HTTPS and is the only way into the bucket |
| Amazon API Gateway | Public HTTP API that receives requests from the browser |
| AWS Lambda | Python function that runs the backend logic |
| Amazon DynamoDB | NoSQL table that stores the notes |
| AWS IAM | Gives Lambda permission to use the table, nothing more |
| Amazon CloudWatch | Collects Lambda logs for debugging |

---

## 5. How a Request Flows

1. The user opens the CloudFront address. CloudFront fetches the page files from the private S3 bucket and returns them.
2. The page loads `config.js`, which holds the API Gateway base URL.
3. When the user adds a note, `app.js` sends a `POST` request to the API.
4. API Gateway matches the route and invokes the Lambda function.
5. Lambda validates the text, creates an id and timestamp, and writes the item to DynamoDB.
6. The response travels back through API Gateway to the browser, and the page updates.

Listing and deleting follow the same path with `GET` and `DELETE`.

---

## 6. API Reference

| Method | Path | What it does | Success response |
|---|---|---|---|
| GET | `/notes` | Returns all notes, newest first | 200 with a list of notes |
| POST | `/notes` | Saves a new note from `{"text": "..."}` | 201 with the saved note |
| DELETE | `/notes/{id}` | Deletes the note with that id | 200 with the deleted id |
| OPTIONS | any | CORS preflight | 204 |

Each note looks like this:

```json
{
  "id": "be66e759-71bd-42af-b4a8-84c28d42ceda",
  "text": "Buy groceries",
  "created": "2026-11-23T05:30:00+00:00"
}
```

The server creates the `id` and `created` values, so the client cannot choose them. Empty or invalid input returns a 400 error.

---

## 7. Project Structure

```
project/
|-- frontend/
|   |-- index.html          # page layout
|   |-- style.css           # styling
|   |-- app.js              # fetch calls to the API
|   `-- config.js           # holds the API base URL
|-- backend/
|   `-- lambda_function.py  # the whole API in one Lambda function
|-- images/                 # screenshots and diagram used in this README
`-- README.md
```

---

## 8. Deployment Walkthrough

The stack was built back to front, so every piece had something to connect to.

1. **DynamoDB:** create a table named `notes` with partition key `id` (String) and on-demand capacity.
2. **Lambda:** create a Python function, paste in `backend/lambda_function.py`, and set the environment variable `TABLE_NAME=notes`.
3. **IAM:** add an inline policy to the Lambda role allowing the DynamoDB actions the code uses (`PutItem`, `Scan`, `DeleteItem`) on the notes table only.
4. **Test the function** with sample events for GET, POST and DELETE before adding any API.
5. **API Gateway:** create an HTTP API with routes `GET /notes`, `POST /notes` and `DELETE /notes/{id}`, all integrated with the Lambda, then enable CORS.
6. **Frontend config:** put the API Gateway invoke URL (no trailing slash and without `/notes`) into `frontend/config.js`.
7. **S3:** create a private bucket with Block Public Access on, and upload the four frontend files at the top level.
8. **CloudFront:** create a distribution with the bucket as origin, Origin Access Control enabled, and `index.html` as the default root object.

---

## 9. Proof of Deployment

### Live application

The site served from CloudFront with a note added.

![Live website](images/01-webpage.png)

The API returning the stored notes as JSON, with ids and timestamps.

![API output showing notes](images/02-invoke%20url%20%28showing%20the%20proof%20of%20notes%20like%20id%2C%20time%20etc.%29.png)

### API Gateway

Routes for GET, POST and DELETE.

![API Gateway routes](images/03-%20apigateway%20%28Routes%20overview%29.png)

CORS configuration.

![API Gateway CORS settings](images/04-%20apigateway%20%28cors%20overview%29.png)

API overview.

![notes-api overview](images/05%20-%20apiGateway%20%28notes-api%20overview%29.png)

### Lambda

Function code and trigger diagram.

![Lambda code and diagram](images/07%20-%20Lambda%20%28code%20%2B%20diagram%29.png)

Configuration, including the `TABLE_NAME` environment variable.

![Lambda configuration and environment variable](images/08%20-%20lamda%20%28configuration%20%2B%20Enviroment%20variable%20%29.png)

### IAM

The execution role and its permissions.

![IAM role overview](images/09%20-%20IAM%20roles%20%28overview%29.png)

### DynamoDB

The table definition.

![DynamoDB table](images/10%20-%20DyanamoDB%20table.png)

Notes stored as items.

![DynamoDB items](images/11%20-%20DynamoDB%20%28explore%20item%29.png)

### S3

The private bucket holding the four frontend files.

![S3 bucket with four files](images/06%20-%20S3bucket%20%28overview%20contanis%204%20files%29.png)

### CloudFront

The distribution.

![CloudFront distribution](images/12%20-%20cloudfront%20%28Distribution%29.png)

The S3 origin with Origin Access Control.

![CloudFront origin settings](images/13%20-%20CloudFront%20%28%20origin%20overview%20%29.png)

---

## 10. Security Decisions

- **Private bucket.** Block Public Access is on. The bucket cannot be opened directly, only through CloudFront with Origin Access Control.
- **Least privilege.** The Lambda role is limited to the DynamoDB actions the code needs, on the notes table only.
- **No hardcoded values.** The table name comes from an environment variable and the API address from `config.js`.
- **Server-side data.** The server generates ids and timestamps and validates the note text.
- **No secrets in the repository.** The API URL is public by design. No access keys are stored anywhere in the code.

---

## 11. Challenges and What I Learned

- **Build order matters.** Building back to front (database, function, API, then website) meant each step could be tested before the next one.
- **Testing in layers.** I tested Lambda alone with test events, then the API in the browser, then the full site. This made faults easy to locate.
- **Route paths matter.** The delete button failed because the route was created as `/notes` instead of `/notes/{id}`. Checking the route table in API Gateway found it.
- **Base URL versus full path.** The frontend adds `/notes` itself, so the config must hold only the base URL.
- **CORS.** A browser app on one domain calling an API on another needs explicit CORS settings on the API and in the function responses.
- **Private S3 with CloudFront.** Origin Access Control keeps the bucket private while still serving the site publicly.

---

## 12. Future Improvements

- Restrict CORS to the CloudFront domain instead of allowing any origin
- Rebuild the stack with CloudFormation or Terraform (infrastructure as code)
- Add a CI/CD pipeline that deploys on every push
- Add user login with Amazon Cognito so each person sees only their own notes
- Add CloudWatch alarms for Lambda errors
- Attach a custom domain with Route 53 and an ACM certificate

---

## 13. Author

**Sahil Dewan**
B.Sc. Information Technology graduate, aspiring AWS Solutions Architect

- GitHub: [github.com/sahildewa](https://github.com/sahildewa)
- LinkedIn: [linkedin.com/in/sahil-dewan995](https://linkedin.com/in/sahil-dewan995)
- Email: sahildewan995@gmail.com

Other projects: [CloudMart](https://github.com/sahildewa/CloudMart), [StudyHubs](https://github.com/sahildewa/StudyHubs), [CloudPhotoVault](https://github.com/sahildewa/CloudPhotoVault)
