// awsCostAnalyzer.js
// Main entry point for AI AWS Cost Analysis

const AWS = require('aws-sdk');
const fs = require('fs');
const path = require('path');

// Load credentials from ~/.aws/credentials if not running in production
function getAWSCredentials() {
  const credentialsPath = path.join(require('os').homedir(), '.aws', 'credentials');
  if (fs.existsSync(credentialsPath)) {
    return new AWS.SharedIniFileCredentials();
  }
  throw new Error('AWS credentials not found. Please configure ~/.aws/credentials or set up an IAM role.');
}

// Configure AWS SDK
function configureAWS() {
  if (process.env.AWS_ROLE_ARN) {
    // Use IAM role (production)
    const sts = new AWS.STS();
    return sts.assumeRole({
      RoleArn: process.env.AWS_ROLE_ARN,
      RoleSessionName: 'AICostAnalysisSession',
    }).promise().then(data => {
      AWS.config.update({
        accessKeyId: data.Credentials.AccessKeyId,
        secretAccessKey: data.Credentials.SecretAccessKey,
        sessionToken: data.Credentials.SessionToken,
        region: process.env.AWS_REGION || 'us-east-1',
      });
    });
  } else {
    // Use local credentials
    AWS.config.credentials = getAWSCredentials();
    AWS.config.update({ region: process.env.AWS_REGION || 'us-east-1' });
    return Promise.resolve();
  }
}

// List all AWS services used in the account
async function listUsedServices() {
  // This is a simplified version. For full tracking, enumerate all resources via AWS Config, Resource Groups Tagging API, etc.
  const ce = new AWS.CostExplorer();
  const params = {
    TimePeriod: {
      Start: new Date(new Date().setDate(1)).toISOString().slice(0, 10),
      End: new Date().toISOString().slice(0, 10),
    },
    Granularity: 'MONTHLY',
    Metrics: ['UnblendedCost'],
    GroupBy: [{ Type: 'DIMENSION', Key: 'SERVICE' }],
  };
  const data = await ce.getCostAndUsage(params).promise();
  return data.ResultsByTime[0].Groups.map(g => ({
    service: g.Keys[0],
    cost: g.Metrics.UnblendedCost.Amount,
    unit: g.Metrics.UnblendedCost.Unit,
  }));
}

// Main analysis function
async function analyzeAWSCosts() {
  await configureAWS();
  const services = await listUsedServices();
  // TODO: Add AI-powered analysis here
  return services;
}

if (require.main === module) {
  analyzeAWSCosts()
    .then(services => {
      console.log('AWS Services Used and Costs:');
      services.forEach(s => console.log(`${s.service}: $${parseFloat(s.cost).toFixed(2)} ${s.unit}`));
    })
    .catch(err => {
      console.error('Error analyzing AWS costs:', err.message);
    });
}

module.exports = {
  analyzeAWSCosts,
  listUsedServices,
};
