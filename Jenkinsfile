pipeline {
    agent any
    stages {
        stage('Checkout') {
            steps { checkout scm }
        }
        stage('Python setup') {
            steps {
                sh 'python3 --version'
                sh 'python3 -m venv .venv'
                sh '. .venv/bin/activate && pip install -r requirements.txt'
            }
        }
        stage('Tests') {
            steps {
                sh '. .venv/bin/activate && pytest -q'
            }
        }
        stage('Build Docker image') {
            steps {
                sh 'docker build -t medcart:${BUILD_NUMBER} .'
            }
        }
    }
    post {
        always { echo 'MedCart CI pipeline finished. Check stage results above.' }
    }
}
