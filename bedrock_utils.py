"""
Amazon Bedrock Integration for AI-Powered Cost Analysis
"""

import json
import boto3
from botocore.exceptions import ClientError
from flask import current_app


def get_bedrock_client():
    """Get Bedrock Runtime client"""
    try:
        bedrock = boto3.client(
            service_name='bedrock-runtime',
            region_name='us-east-1'
        )
        return bedrock, None
    except Exception as e:
        return None, f"Failed to create Bedrock client: {str(e)}"


def analyze_costs_with_bedrock(services, total_cost):
    """
    Use Amazon Bedrock to analyze AWS costs and provide insights
    
    Args:
        services: List of services with cost data
        total_cost: Total monthly cost
        
    Returns:
        tuple: (analysis_text, error)
    """
    if not services:
        return "No cost data available for analysis.", None
    
    try:
        bedrock, error = get_bedrock_client()
        if error:
            return None, error
        
        # Prepare cost data for analysis
        cost_summary = {
            "total_monthly_cost": total_cost,
            "number_of_services": len(services),
            "top_services": [
                {
                    "service": s['service'],
                    "cost": s['cost'],
                    "percentage": (s['cost'] / total_cost * 100) if total_cost > 0 else 0
                }
                for s in services[:10]  # Top 10 services
            ]
        }
        
        # Create prompt for Bedrock
        prompt = f"""You are an AWS cost optimization expert. Analyze the following AWS cost data and provide actionable insights.

Cost Summary:
- Total Monthly Cost: ${total_cost:.2f}
- Number of Services Used: {len(services)}

Top Services by Cost:
{json.dumps(cost_summary['top_services'], indent=2)}

Please provide:
1. **Cost Overview**: Brief summary of the spending pattern
2. **Top Cost Drivers**: Identify the 3 most expensive services and their impact
3. **Optimization Opportunities**: Specific recommendations to reduce costs
4. **Best Practices**: AWS cost optimization tips relevant to these services
5. **Potential Savings**: Estimate potential monthly savings if recommendations are followed

Keep the analysis concise, actionable, and focused on cost optimization."""

        # Call Bedrock with Claude model
        response = bedrock.invoke_model(
            modelId='anthropic.claude-3-sonnet-20240229-v1:0',
            contentType='application/json',
            accept='application/json',
            body=json.dumps({
                "anthropic_version": "bedrock-2023-05-31",
                "max_tokens": 2000,
                "temperature": 0.7,
                "messages": [
                    {
                        "role": "user",
                        "content": prompt
                    }
                ]
            })
        )
        
        # Parse response
        response_body = json.loads(response['body'].read())
        analysis = response_body['content'][0]['text']
        
        return analysis, None
        
    except ClientError as e:
        error_code = e.response['Error']['Code']
        error_message = e.response['Error']['Message']
        
        if error_code == 'AccessDeniedException':
            return None, 'Access denied to Amazon Bedrock. Please ensure your AWS credentials have bedrock:InvokeModel permission.'
        elif error_code == 'ResourceNotFoundException':
            return None, 'Bedrock model not found. Please ensure Claude 3 Sonnet is available in your region.'
        elif error_code == 'ThrottlingException':
            return None, 'Bedrock API rate limit exceeded. Please try again in a moment.'
        else:
            return None, f'Bedrock Error ({error_code}): {error_message}'
            
    except Exception as e:
        return None, f'Failed to analyze costs with Bedrock: {str(e)}'


def get_cost_recommendations(services, total_cost):
    """
    Get quick cost optimization recommendations using Bedrock
    
    Args:
        services: List of services with cost data
        total_cost: Total monthly cost
        
    Returns:
        tuple: (recommendations_list, error)
    """
    if not services or total_cost == 0:
        return [], None
    
    try:
        bedrock, error = get_bedrock_client()
        if error:
            return None, error
        
        # Get top 5 most expensive services
        top_services = sorted(services, key=lambda x: x['cost'], reverse=True)[:5]
        
        prompt = f"""As an AWS cost optimization expert, provide 5 specific, actionable recommendations to reduce costs for these AWS services:

Services:
{json.dumps([{'service': s['service'], 'cost': f"${s['cost']:.2f}"} for s in top_services], indent=2)}

Total Monthly Cost: ${total_cost:.2f}

Provide exactly 5 recommendations in this format:
1. [Service Name]: [Specific action to reduce cost]
2. [Service Name]: [Specific action to reduce cost]
...

Keep each recommendation concise (one sentence) and actionable."""

        response = bedrock.invoke_model(
            modelId='anthropic.claude-3-sonnet-20240229-v1:0',
            contentType='application/json',
            accept='application/json',
            body=json.dumps({
                "anthropic_version": "bedrock-2023-05-31",
                "max_tokens": 500,
                "temperature": 0.5,
                "messages": [
                    {
                        "role": "user",
                        "content": prompt
                    }
                ]
            })
        )
        
        response_body = json.loads(response['body'].read())
        recommendations_text = response_body['content'][0]['text']
        
        # Parse recommendations into list
        recommendations = []
        for line in recommendations_text.split('\n'):
            line = line.strip()
            if line and (line[0].isdigit() or line.startswith('-') or line.startswith('•')):
                # Remove numbering and clean up
                rec = line.lstrip('0123456789.-•) ').strip()
                if rec:
                    recommendations.append(rec)
        
        return recommendations[:5], None  # Return max 5 recommendations
        
    except Exception as e:
        current_app.logger.error(f"Failed to get recommendations: {str(e)}")
        return [], None  # Return empty list on error, don't break the page


def format_analysis_for_display(analysis_text):
    """
    Format Bedrock analysis text for HTML display
    
    Args:
        analysis_text: Raw analysis text from Bedrock
        
    Returns:
        dict: Formatted sections for display
    """
    if not analysis_text:
        return {}
    
    sections = {}
    current_section = None
    current_content = []
    
    for line in analysis_text.split('\n'):
        line = line.strip()
        
        # Check if line is a section header
        if line.startswith('**') and line.endswith('**'):
            # Save previous section
            if current_section:
                sections[current_section] = '\n'.join(current_content)
            
            # Start new section
            current_section = line.strip('*').strip(':').strip()
            current_content = []
        elif line and current_section:
            current_content.append(line)
    
    # Save last section
    if current_section:
        sections[current_section] = '\n'.join(current_content)
    
    return sections
