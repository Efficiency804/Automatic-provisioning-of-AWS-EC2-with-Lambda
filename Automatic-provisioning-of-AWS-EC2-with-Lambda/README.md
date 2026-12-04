# AWS Serverless Resource Provisioner

A hands-on AWS cloud infrastructure automation lab. An AWS Lambda function written in Python uses the Boto3 SDK to provision an S3 bucket and an EC2 instance on demand.

## Architecture

```text
                         Invoke / Test event
                                 |
                                 v
                      AWS Lambda (Python)
                                 |
                     Assumes execution role
                                 |
                +----------------+----------------+
                |                |                |
                v                v                v
          Amazon S3         Amazon EC2      SSM Parameter Store
       Create bucket       Launch t2.micro   Read latest Amazon
       Block public access  in default VPC    Linux AMI ID
       Enable encryption   Apply tags
```

## What the project demonstrates

- AWS Lambda and serverless execution
- Python scripting and the Boto3 AWS SDK
- IAM execution roles, trust policies and least-privilege permissions
- S3 bucket provisioning, default encryption and S3 Block Public Access
- EC2 instance provisioning and resource tagging
- SSM Parameter Store for dynamic AMI discovery
- Region-aware S3 bucket creation, including the `us-east-1` exception
- AWS CLI, Linux/WSL, testing and troubleshooting

## Repository contents

| File | Purpose |
|---|---|
| `provisioner.py` | Lambda function source code |
| `lambda-trust-policy.json` | Trust policy allowing Lambda to assume the execution role |
| `lambda-execution-policy.json` | Permissions used by the Lambda function |
| `.gitignore` | Excludes local and sensitive files |

## Prerequisites

- An AWS account and permission to create IAM roles, Lambda functions, S3 buckets and EC2 instances
- AWS CLI v2 configured locally, or access to the AWS Management Console
- Python 3.12 or a Lambda-supported Python runtime
- A default VPC with at least one subnet
- EC2 capacity and `t2.micro` availability in the selected region

## Deployment

### 1. Create the Lambda execution role

In IAM, create a role for the **AWS service → Lambda**.

Use `lambda-trust-policy.json` as the role trust policy, or select the Lambda use case in the console. Attach the managed policy `AWSLambdaBasicExecutionRole` for CloudWatch logging.

Add the permissions in `lambda-execution-policy.json` as an inline policy. Review and scope the policy further for your account and environment before production use. The EC2 launch permissions are broad because this is a learning lab.

### 2. Create the Lambda function

1. Open AWS Lambda and choose **Create function → Author from scratch**.
2. Name it `resource-provisioner`.
3. Select a supported Python runtime.
4. Choose **Use an existing role** and select the execution role created above.
5. In the Code tab, paste the contents of `provisioner.py` into `lambda_function.py`, or upload the file and set the handler to `provisioner.lambda_handler`.
6. Set the timeout to 60 seconds or more for the lab.

If you pasted the code into `lambda_function.py`, set the handler to:

```text
lambda_function.lambda_handler
```

If you uploaded `provisioner.py`, set the handler to:

```text
provisioner.lambda_handler
```

### 3. Configure environment variables (optional)

| Variable | Example | Default |
|---|---|---|
| `INSTANCE_TYPE` | `t2.micro` | `t2.micro` |
| `BUCKET_PREFIX` | `devlab-resource-provisioner` | `devlab-resource-provisioner` |
| `AMI_PARAMETER` | `/aws/service/ami-amazon-linux-latest/al2023-ami-kernel-6.1-x86_64` | Same |

The function reads the Lambda region from the `AWS_REGION` environment variable automatically.

### 4. Test

Create a Lambda test event containing:

```json
{}
```

Run the test. A successful response should contain an S3 bucket name and an EC2 instance ID.

### 5. Verify the resources

- **S3:** confirm the bucket exists, default encryption is enabled, and all Block Public Access settings are enabled.
- **EC2:** confirm the instance exists and has the `resource-provisioner-ec2` Name tag.
- **CloudWatch Logs:** inspect the Lambda log group if the invocation fails.

## Run locally (optional)

Install dependencies in a virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install boto3
```

Configure AWS credentials using an approved method, then run your own test harness or invoke the deployed Lambda. Do not put access keys in source code or commit credential files.

## Important security and operational notes

- This is a learning project, not a production-ready provisioning service.
- The Lambda execution role is separate from an IAM user's permissions. Do not attach administrator permissions to the Lambda role.
- The sample policy uses `Resource: "*"` for several EC2 and S3 provisioning actions to keep the lab workable. Production policies should be narrowed and constrained where the AWS service supports resource-level permissions and condition keys.
- The code uses the default VPC and default security group. It does not open inbound ports, but it requests a public IP address for the instance. Review networking requirements before adapting it.
- The function is not idempotent: each successful invocation creates another bucket and instance. Add request validation, duplicate protection, quotas and lifecycle controls before production use.
- A failure after bucket creation can leave the bucket behind. Check the AWS account and clean up partially created resources after failed tests.
- EC2, EBS and S3 resources can incur charges. `t2.micro` may be eligible for Free Tier benefits depending on account status, region and current AWS terms; do not assume it is free.

## Cleanup

1. Terminate the EC2 instance created by the lab.
2. Empty the S3 bucket, then delete it.
3. Delete the Lambda function when no longer needed.
4. Delete the IAM inline policy and execution role if they are no longer required.

Always verify the resource tags and IDs returned by the Lambda invocation before deleting resources.

## Example Git commands

```bash
git init
git add .
git commit -m "Build AWS serverless resource provisioner"
git branch -M main
git remote add origin https://github.com/YOUR-USERNAME/aws-resource-provisioner.git
git push -u origin main
```

Replace `YOUR-USERNAME` with your GitHub username.

## Skills demonstrated

AWS Lambda · Amazon EC2 · Amazon S3 · AWS IAM · AWS Systems Manager Parameter Store · Python · Boto3 · AWS CLI · Linux/WSL · Serverless Architecture · Cloud Infrastructure Automation · IAM Least Privilege · Cloud Resource Tagging · Troubleshooting
