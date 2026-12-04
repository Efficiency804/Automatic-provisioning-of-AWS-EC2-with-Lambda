import json
import os
import uuid

import boto3
from botocore.exceptions import ClientError

# Lambda provides AWS_REGION automatically.
REGION = os.environ.get("AWS_REGION", "us-east-1")
INSTANCE_TYPE = os.environ.get("INSTANCE_TYPE", "t2.micro")
BUCKET_PREFIX = os.environ.get("BUCKET_PREFIX", "devlab-resource-provisioner")
AMI_PARAMETER = os.environ.get(
    "AMI_PARAMETER",
    "/aws/service/ami-amazon-linux-latest/al2023-ami-kernel-6.1-x86_64",
)

s3 = boto3.client("s3", region_name=REGION)
ec2 = boto3.client("ec2", region_name=REGION)
ssm = boto3.client("ssm", region_name=REGION)


def create_bucket(bucket_name: str) -> None:
    """Create a private S3 bucket with default server-side encryption."""
    if REGION == "us-east-1":
        s3.create_bucket(Bucket=bucket_name)
    else:
        s3.create_bucket(
            Bucket=bucket_name,
            CreateBucketConfiguration={"LocationConstraint": REGION},
        )

    s3.put_public_access_block(
        Bucket=bucket_name,
        PublicAccessBlockConfiguration={
            "BlockPublicAcls": True,
            "IgnorePublicAcls": True,
            "BlockPublicPolicy": True,
            "RestrictPublicBuckets": True,
        },
    )

    s3.put_bucket_encryption(
        Bucket=bucket_name,
        ServerSideEncryptionConfiguration={
            "Rules": [
                {
                    "ApplyServerSideEncryptionByDefault": {
                        "SSEAlgorithm": "AES256"
                    }
                }
            ]
        },
    )

    s3.put_bucket_tagging(
        Bucket=bucket_name,
        Tagging={
            "TagSet": [
                {"Key": "Project", "Value": "AWS-Resource-Provisioner"},
                {"Key": "ManagedBy", "Value": "AWS-Lambda"},
            ]
        },
    )


def get_default_networking():
    """Return a subnet and default security group from the default VPC."""
    vpcs = ec2.describe_vpcs(
        Filters=[{"Name": "isDefault", "Values": ["true"]}]
    )["Vpcs"]
    if not vpcs:
        raise RuntimeError(
            "No default VPC found. Configure a subnet and security group "
            "explicitly for this lab."
        )

    vpc_id = vpcs[0]["VpcId"]

    subnets = ec2.describe_subnets(
        Filters=[{"Name": "vpc-id", "Values": [vpc_id]}]
    )["Subnets"]
    if not subnets:
        raise RuntimeError("No subnet found in the default VPC.")

    # Prefer an available subnet; use the first returned subnet.
    subnet_id = subnets[0]["SubnetId"]

    security_groups = ec2.describe_security_groups(
        Filters=[
            {"Name": "vpc-id", "Values": [vpc_id]},
            {"Name": "group-name", "Values": ["default"]},
        ]
    )["SecurityGroups"]
    if not security_groups:
        raise RuntimeError("Default security group not found.")

    return subnet_id, security_groups[0]["GroupId"]


def get_latest_ami_id() -> str:
    response = ssm.get_parameter(Name=AMI_PARAMETER)
    return response["Parameter"]["Value"]


def launch_instance(ami_id: str, subnet_id: str, security_group_id: str):
    response = ec2.run_instances(
        ImageId=ami_id,
        InstanceType=INSTANCE_TYPE,
        MinCount=1,
        MaxCount=1,
        NetworkInterfaces=[
            {
                "DeviceIndex": 0,
                "SubnetId": subnet_id,
                "Groups": [security_group_id],
                "AssociatePublicIpAddress": True,
            }
        ],
        TagSpecifications=[
            {
                "ResourceType": "instance",
                "Tags": [
                    {"Key": "Name", "Value": "resource-provisioner-ec2"},
                    {"Key": "Project", "Value": "AWS-Resource-Provisioner"},
                    {"Key": "ManagedBy", "Value": "AWS-Lambda"},
                ],
            }
        ],
    )
    return response["Instances"][0]["InstanceId"]


def lambda_handler(event, context):
    """Provision one S3 bucket and one EC2 instance."""
    suffix = uuid.uuid4().hex[:12]
    bucket_name = f"{BUCKET_PREFIX}-{REGION}-{suffix}".lower()

    try:
        create_bucket(bucket_name)

        subnet_id, security_group_id = get_default_networking()
        ami_id = get_latest_ami_id()
        instance_id = launch_instance(ami_id, subnet_id, security_group_id)

        return {
            "statusCode": 200,
            "body": json.dumps(
                {
                    "message": "Provisioning successful",
                    "bucket_name": bucket_name,
                    "instance_id": instance_id,
                    "region": REGION,
                    "instance_type": INSTANCE_TYPE,
                    "ami_id": ami_id,
                }
            ),
        }

    except (ClientError, RuntimeError) as error:
        print(f"Provisioning failed: {error}")
        return {
            "statusCode": 500,
            "body": json.dumps(
                {
                    "message": "Provisioning failed",
                    "error": str(error),
                    "bucket_name": bucket_name,
                }
            ),
        }
