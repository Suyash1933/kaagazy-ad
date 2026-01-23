#!/usr/bin/env python3
import aws_cdk as cdk
from kaagazy_infra_stack import KaagazyInfraStack
app = cdk.App()

# Environment will be taken from your AWS CLI configuration (ap-south-1)
KaagazyInfraStack(app, "KaagazyInfraStack")

app.synth()