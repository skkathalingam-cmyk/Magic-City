#include "Characters/MagicCityCharacterBase.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/SpringArmComponent.h"

AMagicCityCharacterBase::AMagicCityCharacterBase()
{
	PrimaryActorTick.bCanEverTick = false;

	GetCapsuleComponent()->InitCapsuleSize(38.0f, 92.0f);

	// Third-person GTA-style camera rotation independence
	bUseControllerRotationPitch = false;
	bUseControllerRotationYaw = false;
	bUseControllerRotationRoll = false;

	UCharacterMovementComponent* MoveComp = GetCharacterMovement();
	MoveComp->bOrientRotationToMovement = true;
	MoveComp->RotationRate = FRotator(0.0f, 540.0f, 0.0f);
	MoveComp->JumpZVelocity = 420.0f;
	MoveComp->AirControl = 0.35f;
	MoveComp->MaxWalkSpeed = WalkSpeed;
	MoveComp->MaxAcceleration = 800.0f;
	MoveComp->MaxWalkSpeedCrouched = 140.0f;
	MoveComp->SetCrouchedHalfHeight(60.0f);
	MoveComp->MinAnalogWalkSpeed = 20.0f;
	MoveComp->GroundFriction = 8.0f;
	MoveComp->BrakingFrictionFactor = 1.0f;
	MoveComp->BrakingDecelerationWalking = 342.0f;
	MoveComp->NavAgentProps.bCanCrouch = true;

	// Direct Mixamo animations place feet at mesh local Z=0; -92cm aligns feet to capsule bottom (-CapsuleHalfHeight)
	GetMesh()->SetRelativeLocation(FVector(0.0f, 0.0f, -92.0f));
	GetMesh()->SetRelativeRotation(FRotator(0.0f, -90.0f, 0.0f));

	// Third-person camera boom
	CameraBoom = CreateDefaultSubobject<USpringArmComponent>(TEXT("CameraBoom"));
	CameraBoom->SetupAttachment(RootComponent);
	CameraBoom->TargetArmLength = 340.0f;
	CameraBoom->SocketOffset = FVector(0.0f, 55.0f, 65.0f);
	CameraBoom->bUsePawnControlRotation = true;
	CameraBoom->bEnableCameraLag = true;
	CameraBoom->CameraLagSpeed = 12.0f;

	FollowCamera = CreateDefaultSubobject<UCameraComponent>(TEXT("FollowCamera"));
	FollowCamera->SetupAttachment(CameraBoom, USpringArmComponent::SocketName);
	FollowCamera->bUsePawnControlRotation = false;
}

void AMagicCityCharacterBase::BeginPlay()
{
	Super::BeginPlay();
	GetCharacterMovement()->MaxWalkSpeed = WalkSpeed;
}

void AMagicCityCharacterBase::Jump()
{
	if (GetCharacterMovement() && GetCharacterMovement()->IsFalling())
	{
		return;
	}

	Super::Jump();
}

bool AMagicCityCharacterBase::CanJumpInternal_Implementation() const
{
	if (GetCharacterMovement() && GetCharacterMovement()->IsFalling())
	{
		return false;
	}

	return Super::CanJumpInternal_Implementation();
}

void AMagicCityCharacterBase::Landed(const FHitResult& Hit)
{
	Super::Landed(Hit);
	if (UCharacterMovementComponent* MoveComp = GetCharacterMovement())
	{
		MoveComp->SetMovementMode(MOVE_Walking);
		const bool bHasInput = MoveComp->GetCurrentAcceleration().SizeSquared2D() > 1.0f;
		if (!bHasInput)
		{
			SetSprinting(false);
			MoveComp->StopMovementImmediately();
			MoveComp->Velocity = FVector::ZeroVector;
		}
		UE_LOG(LogTemp, Warning, TEXT("[Landed] HasInput=%d | VelZ=%.1f | Mode=%d"),
			bHasInput ? 1 : 0, MoveComp->Velocity.Z, static_cast<int32>(MoveComp->MovementMode));
	}
}

void AMagicCityCharacterBase::Move(const FInputActionValue& Value)
{
	const FVector2D MovementVector = Value.Get<FVector2D>();
	if (!Controller || MovementVector.IsNearlyZero())
	{
		return;
	}

	const FRotator ControlRot = Controller->GetControlRotation();
	const FRotator YawRot(0.0f, ControlRot.Yaw, 0.0f);

	const FVector ForwardDir = FRotationMatrix(YawRot).GetUnitAxis(EAxis::X);
	const FVector RightDir = FRotationMatrix(YawRot).GetUnitAxis(EAxis::Y);

	AddMovementInput(ForwardDir, MovementVector.Y);
	AddMovementInput(RightDir, MovementVector.X);
}

void AMagicCityCharacterBase::Look(const FInputActionValue& Value)
{
	const FVector2D LookAxisVector = Value.Get<FVector2D>();
	if (!Controller)
	{
		return;
	}

	AddControllerYawInput(LookAxisVector.X);
	AddControllerPitchInput(LookAxisVector.Y);
}

void AMagicCityCharacterBase::SetSprinting(bool bNewSprinting)
{
	UCharacterMovementComponent* MoveComp = GetCharacterMovement();
	if (!MoveComp || MoveComp->IsFalling())
	{
		return;
	}

	bIsSprinting = bNewSprinting;
	if (bIsSprinting && bIsCrouched)
	{
		UnCrouch();
	}
	MoveComp->MaxWalkSpeed = bIsSprinting ? SprintSpeed : WalkSpeed;
}

void AMagicCityCharacterBase::ToggleCrouch()
{
	if (GetCharacterMovement() && GetCharacterMovement()->IsFalling())
	{
		return;
	}

	if (bIsCrouched)
	{
		UnCrouch();
	}
	else
	{
		SetSprinting(false);
		Crouch();
	}
}

void AMagicCityCharacterBase::OnStartCrouch(float HalfHeightAdjust, float ScaledHalfHeightAdjust)
{
	Super::OnStartCrouch(HalfHeightAdjust, ScaledHalfHeightAdjust);
	if (UCharacterMovementComponent* MoveComp = GetCharacterMovement())
	{
		MoveComp->MaxAcceleration = 342.0f;
	}
	if (CameraBoom)
	{
		CameraBoom->SocketOffset.Z = 38.0f;
	}
}

void AMagicCityCharacterBase::OnEndCrouch(float HalfHeightAdjust, float ScaledHalfHeightAdjust)
{
	Super::OnEndCrouch(HalfHeightAdjust, ScaledHalfHeightAdjust);
	if (UCharacterMovementComponent* MoveComp = GetCharacterMovement())
	{
		MoveComp->MaxAcceleration = 800.0f;
	}
	if (CameraBoom)
	{
		CameraBoom->SocketOffset.Z = 65.0f;
	}
}
