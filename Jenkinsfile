
pipeline {
    agent any

    stages {
        stage('Checkout') {
            steps {
                checkout scm
            }
        }

        stage('Python Setup') {
            steps {
                bat 'python --version'
                bat 'python -m venv .venv'
                bat '.venv\\Scripts\\python.exe -m pip install --upgrade pip'
                bat '.venv\\Scripts\\python.exe -m pip install -r requirements.txt'
            }
        }

        stage('Run Tests') {
            steps {
                bat '.venv\\Scripts\\python.exe -m pytest -q'
            }
        }

        stage('Build Docker Image') {
            steps {
                bat '"C:\\Users\\Jeyetri Sindhu\\AppData\\Local\\Programs\\DockerDesktop\\resources\\bin\\docker.exe" build -t medcart:%BUILD_NUMBER% .'
            }
        }
    }

    post {
        always {
            echo 'MedCart CI pipeline finished. Check stage results above.'
        }
    }
}
