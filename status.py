import boto3

REGIONS = ["ap-southeast-2", "ap-south-1"]


def lambda_handler(event, context):
    for region in REGIONS:
        print(f"=== {region} ===")

        asg = boto3.client("autoscaling", region_name=region)
        group = asg.describe_auto_scaling_groups(
            AutoScalingGroupNames=["app-asg"]
        )["AutoScalingGroups"][0]
        print(f"ASG: desired={group['DesiredCapacity']} running={len(group['Instances'])}")

        elb = boto3.client("elbv2", region_name=region)
        target_group = elb.describe_target_groups(Names=["app-tg"])["TargetGroups"][0]
        health = elb.describe_target_health(TargetGroupArn=target_group["TargetGroupArn"])
        for target in health["TargetHealthDescriptions"]:
            print(f"Target {target['Target']['Id']}: {target['TargetHealth']['State']}")

    print("=== Route 53 health check ===")
    route53 = boto3.client("route53")
    for check in route53.list_health_checks()["HealthChecks"]:
        observations = route53.get_health_check_status(
            HealthCheckId=check["Id"]
        )["HealthCheckObservations"]
        passed = sum(
            o["StatusReport"]["Status"].startswith("Success") for o in observations
        )
        name = check["HealthCheckConfig"].get("FullyQualifiedDomainName")
        print(f"{name}: {passed}/{len(observations)} success")
