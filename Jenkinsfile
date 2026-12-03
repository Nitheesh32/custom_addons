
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

                            # Locate WSL
                            $wslExe = "$env:WINDIR\\System32\\wsl.exe"

                            if (!(Test-Path $wslExe)) {
                                throw "WSL executable not found"
                            }

                            Write-Host "WSL executable: $wslExe"

                            # Fetch Jenkins GUI credential
                            $keyFile = $env:SSH_PRIVATE_KEY
                            $sshUser = $env:SSH_USERNAME

                            if (!(Test-Path $keyFile)) {
                                throw "Jenkins SSH credential file not found"
                            }

                            Write-Host "Jenkins SSH credential fetched successfully."

                            # Check WSL
                            Write-Host "Checking WSL distribution..."

                            & $wslExe -d $env:WSL_DISTRO -- whoami

                            if ($LASTEXITCODE -ne 0) {
                                throw "Cannot access WSL distribution"
                            }

                            # Check SSH and rsync
                            Write-Host "Checking SSH and rsync..."

                            & $wslExe -d $env:WSL_DISTRO -- bash -lc "command -v ssh && command -v rsync"

                            if ($LASTEXITCODE -ne 0) {
                                throw "SSH or rsync is missing"
                            }

                            # Convert Windows paths manually
                            function Convert-ToWslPath($windowsPath) {

                                if ($windowsPath.Length -lt 3 -or
                                    $windowsPath[1] -ne ':' -or
                                    $windowsPath[2] -ne [char]92 -or
                                    $windowsPath[0] -notmatch '^[A-Za-z]$') {
                                    throw "Invalid Windows path: $windowsPath"
                                }

                                $drive = $windowsPath[0].ToString().ToLowerInvariant()
                                $remaining = $windowsPath.Substring(3).Replace([char]92, '/')

                                return "/mnt/$drive/$remaining"
                            }

                            Write-Host "Converting Windows paths..."

                            $keyWsl = Convert-ToWslPath $keyFile
                            $workspaceWsl = Convert-ToWslPath $env:WORKSPACE

                            Write-Host "WSL key path: $keyWsl"
                            Write-Host "WSL workspace: $workspaceWsl"

                            # Verify WSL can read Jenkins credential
                            & $wslExe -d $env:WSL_DISTRO -- test -r "$keyWsl"

                            if ($LASTEXITCODE -ne 0) {
                                throw "WSL cannot read Jenkins SSH credential"
                            }

                            # Ensure Linux SSH permissions
                            & $wslExe -d $env:WSL_DISTRO -- chmod 600 "$keyWsl"

                            if ($LASTEXITCODE -ne 0) {
                                throw "Unable to set SSH key permissions. Check WSL metadata settings."
                            }

                            # Verify permissions
                            & $wslExe -d $env:WSL_DISTRO -- bash -lc "test `$(stat -c %a '$keyWsl') = 600"

                            if ($LASTEXITCODE -ne 0) {
                                throw "SSH private key permissions are not 600"
                            }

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

if [ ! -r "$KEY_FILE" ]; then
    echo "Jenkins SSH key is not readable"
    exit 1
fi

if [ ! -d "$SOURCE_DIR" ]; then
    echo "Custom addons directory not found: $SOURCE_DIR"
    exit 1
fi

command -v ssh >/dev/null
command -v rsync >/dev/null

# Use the exact key file provided by Jenkins
SSH_OPTS=(
    -i "$KEY_FILE"
    -o IdentitiesOnly=yes
    -o StrictHostKeyChecking=accept-new
    -o LogLevel=ERROR
)

echo "Testing SSH connection..."

ssh "${SSH_OPTS[@]}" "$REMOTE" "whoami"

echo "SSH connection successful."

# Prepare remote directory
echo "Creating remote addons directory..."

REMOTE_DIR_Q=$(printf '%q' "$ADDONS_PATH")
REMOTE_OWNER_Q=$(printf '%q' "$SSH_USER:$SSH_USER")

ssh "${SSH_OPTS[@]}" "$REMOTE" \
    "sudo mkdir -p $REMOTE_DIR_Q && sudo chown -R $REMOTE_OWNER_Q $REMOTE_DIR_Q"

echo "Remote addons directory ready."

# Deploy using rsync
echo "Transferring custom addons..."

RSYNC_SSH="ssh -i '$KEY_FILE' -o IdentitiesOnly=yes -o StrictHostKeyChecking=accept-new -o LogLevel=ERROR"

rsync -az \
    --human-readable \
    --itemize-changes \
    --exclude='__pycache__/' \
    --exclude='*.pyc' \
    -e "$RSYNC_SSH" \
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

                            # Execute Bash script through WSL
                            Write-Host "Starting WSL deployment..."

                            $bashScript | & $wslExe -d $env:WSL_DISTRO -- bash -s -- `
                                "$keyWsl" `
                                "$workspaceWsl" `
                                "$sshUser" `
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
