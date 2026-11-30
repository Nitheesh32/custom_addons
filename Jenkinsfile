
pipeline {
    agent any

    environment {
        EC2_HOST = credentials('ec2-instance')
        CUSTOM_ADDONS_PATH = credentials('addons-path')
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

                            # Locate WSL executable
                            $wslExe = "$env:WINDIR\\System32\\wsl.exe"

                            if (-not (Test-Path $wslExe)) {
                                throw "WSL executable not found: $wslExe"
                            }

                            Write-Host "WSL executable: $wslExe"

                            # Verify private key
                            $keyFile = $env:SSH_PRIVATE_KEY

                            if (-not (Test-Path $keyFile)) {
                                throw "SSH private key not found: $keyFile"
                            }

                            # Check WSL distribution
                            Write-Host "Checking WSL distribution..."

                            & $wslExe -d $env:WSL_DISTRO -- bash -c "whoami"

                            if ($LASTEXITCODE -ne 0) {
                                throw "Unable to access WSL distribution: $env:WSL_DISTRO"
                            }

                            # Check SSH and rsync
                            Write-Host "Checking SSH and rsync..."

                            & $wslExe -d $env:WSL_DISTRO -- bash -c "command -v ssh && command -v rsync"

                            if ($LASTEXITCODE -ne 0) {
                                throw "SSH or rsync is missing in WSL"
                            }

                            # Convert Windows paths to Linux paths
                            Write-Host "Converting paths for WSL..."

                            $keyWsl = & $wslExe -d $env:WSL_DISTRO -- wslpath -u "$keyFile"

                            if ($LASTEXITCODE -ne 0) {
                                throw "Failed to convert SSH key path"
                            }

                            $workspaceWsl = & $wslExe -d $env:WSL_DISTRO -- wslpath -u "$env:WORKSPACE"

                            if ($LASTEXITCODE -ne 0) {
                                throw "Failed to convert workspace path"
                            }

                            $keyWsl = ($keyWsl | Out-String).Trim()
                            $workspaceWsl = ($workspaceWsl | Out-String).Trim()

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

echo "Checking deployment source..."

if [ ! -f "$KEY_FILE" ]; then
    echo "SSH key file not found: $KEY_FILE"
    exit 1
fi

if [ ! -d "$SOURCE_DIR" ]; then
    echo "Custom addons directory not found: $SOURCE_DIR"
    exit 1
fi

command -v ssh >/dev/null || exit 1
command -v rsync >/dev/null || exit 1

# Create Linux temporary copy of SSH key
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

echo "Remote addons directory ready."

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

                            # Execute deployment through WSL
                            Write-Host "Starting WSL deployment..."

                            & $wslExe -d $env:WSL_DISTRO -- bash -s -- `
                                "$keyWsl" `
                                "$workspaceWsl" `
                                "$env:SSH_USERNAME" `
                                "$env:EC2_HOST" `
                                "$env:CUSTOM_ADDONS_PATH" `
                                $bashScript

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
