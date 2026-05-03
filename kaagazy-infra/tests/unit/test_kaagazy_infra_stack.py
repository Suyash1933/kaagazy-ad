import aws_cdk as core
import aws_cdk.assertions as assertions

from kaagazy_infra.kaagazy_infra_stack import KaagazyInfraStack

# example tests. To run these tests, uncomment this file along with the example
# resource in kaagazy_infra/kaagazy_infra_stack.py
def test_sqs_queue_created():
    app = core.App()
    stack = KaagazyInfraStack(app, "kaagazy-infra")
    template = assertions.Template.from_stack(stack)

#     template.has_resource_properties("AWS::SQS::Queue", {
#         "VisibilityTimeout": 300
#     })
