
pipeline {
    agent any

    environment {
        EC2_HOST = credentials('ec2-instance')
        EC2_USER = credentials('ec2-user')
        CUSTOM_ADDONS_PATH = credentials('addons-path')
    }

    stages {

        stage('Checkout') {
            steps {
                git branch: 'main',
                    url: 'https://github.com/Nitheesh32/custom_addons.git'
            }
        }

        stage('Test') {
            steps {
                echo 'Testing...'
                bat 'python -m compileall custom_addons'
                echo 'Test completed.'
            }
        }
        


pipeline {
    agent any

    environment {
        EC2_HOST = credentials('ec2-instance')
        CUSTOM_ADDONS_PATH = credentials('addons-path')

        // Change this if your WSL distribution has a different name
        WSL_DISTRO = 'Ubuntu-24.04'
    }

    stages {

        stage('Checkout') {
            steps {
                git branch: 'main',
                    url: 'https://github.com/Nitheesh32/custom_addons.git'
            }
        }

        stage('Test') {
            steps {
                echo 'Testing Python addons...'

                bat 'python -m compileall custom_addons'

                echo 'Test completed successfully.'
            }
        }

        stage('Deploy') {
            steps {
                echo 'Deploying using WSL Ubuntu, SSH and rsync...'

                withCredentials([
                    sshUserPrivateKey(
                        credentialsId: 'EC2_SSH_PRIVATE_KEY',
                        keyFileVariable: 'SSH_PRIVATE_KEY',
                        usernameVariable: 'SSH_USERNAME'
                    )
                ]) {

                    powershell '''
                        $ErrorActionPreference = 'Stop'

                        try {

                            # Get Windows private key path
                            $keyFile = $env:SSH_PRIVATE_KEY

                            if (-not (Test-Path $keyFile)) {
                                throw "SSH private key not found"
                            }

                            # Convert Windows paths to WSL paths
                            Write-Host "Converting paths for WSL..."

                            $keyWsl = & wsl.exe -d $env:WSL_DISTRO -- wslpath -u "$keyFile"

                            if ($LASTEXITCODE -ne 0) {
                                throw "Failed to convert SSH key path"
                            }

                            $workspaceWsl = & wsl.exe -d $env:WSL_DISTRO -- wslpath -u "$env:WORKSPACE"

                            if ($LASTEXITCODE -ne 0) {
                                throw "Failed to convert workspace path"
                            }

                            $keyWsl = $keyWsl.Trim()
                            $workspaceWsl = $workspaceWsl.Trim()

                            Write-Host "WSL key path: $keyWsl"
                            Write-Host "WSL workspace: $workspaceWsl"

                            # Bash deployment script
                            $bashScript = @'
set -euo pipefail

KEY_FILE="$1"
WORKSPACE="$2"
SSH_USER="$3"
EC2_HOST="$4"
ADDONS_PATH="$5"

REMOTE="$SSH_USER@$EC2_HOST"
SOURCE_DIR="$WORKSPACE/custom_addons"

echo "Checking WSL requirements..."

command -v ssh >/dev/null || {
    echo "SSH client is not installed"
    exit 1
}

command -v rsync >/dev/null || {
    echo "rsync is not installed in WSL"
    exit 1
}

# Verify source directory
if [ ! -d "$SOURCE_DIR" ]; then
    echo "Custom addons directory not found: $SOURCE_DIR"
    exit 1
fi

# Copy key to Linux temporary directory
# This avoids Windows permission problems with SSH
TEMP_KEY=$(mktemp)

trap 'rm -f "$TEMP_KEY"' EXIT

cp "$KEY_FILE" "$TEMP_KEY"
chmod 600 "$TEMP_KEY"

# SSH options
SSH_OPTS=(
    -i "$TEMP_KEY"
    -o IdentitiesOnly=yes
    -o StrictHostKeyChecking=accept-new
    -o LogLevel=ERROR
)

echo "Testing SSH connection..."

ssh "${SSH_OPTS[@]}" "$REMOTE" "whoami"

echo "SSH connection successful."

# Create remote addons directory
echo "Creating remote addons directory..."

REMOTE_DIR_Q=$(printf '%q' "$ADDONS_PATH")
REMOTE_OWNER_Q=$(printf '%q' "$SSH_USER:$SSH_USER")

ssh "${SSH_OPTS[@]}" "$REMOTE" \
    "sudo mkdir -p $REMOTE_DIR_Q && sudo chown -R $REMOTE_OWNER_Q $REMOTE_DIR_Q"

echo "Remote directory ready."

# Transfer addons using rsync
echo "Transferring addons using rsync..."

rsync -az \
    --human-readable \
    --itemize-changes \
    --exclude='__pycache__/' \
    --exclude='*.pyc' \
    -e "ssh -i $TEMP_KEY -o IdentitiesOnly=yes -o StrictHostKeyChecking=accept-new -o LogLevel=ERROR" \
    "$SOURCE_DIR/" \
    "$REMOTE:$ADDONS_PATH/"

echo "Addon transfer completed."

# Restart Odoo
echo "Restarting Odoo service..."

ssh "${SSH_OPTS[@]}" "$REMOTE" \
    "sudo systemctl restart odoo-server"

echo "Checking Odoo service status..."

ssh "${SSH_OPTS[@]}" "$REMOTE" \
    "sudo systemctl is-active odoo-server"

echo "Deployment completed successfully."
'@

                            Write-Host "Starting WSL deployment..."

                            & wsl.exe -d $env:WSL_DISTRO -- bash -lc $bashScript _ `
                                "$keyWsl" `
                                "$workspaceWsl" `
                                "$env:SSH_USERNAME" `
                                "$env:EC2_HOST" `
                                "$env:CUSTOM_ADDONS_PATH"

                            if ($LASTEXITCODE -ne 0) {
                                throw "WSL deployment failed"
                            }

                            Write-Host "Deployment successful."

                        }
                        finally {
                            Write-Host "Deployment stage finished."
                        }
                    '''
                }
            }
        }
    }
}



    }
}
